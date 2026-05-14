import casadi as ca


class MPCController:

    def __init__(
        self,
        horizon=24,
        dt=60,
        battery_capacity_kwh=25,
        hydrogen_capacity_kwh=30.5
    ):

        self.N = horizon

        self.dt = dt

        self.battery_capacity_ws = (
            battery_capacity_kwh
            * 1000
            * 3600
        )

        self.hydrogen_capacity_ws = (
            hydrogen_capacity_kwh
            * 1000
            * 3600
        )

        self._build_problem()

    def _build_problem(self):

        opti = ca.Opti()

        # =========================
        # Variáveis
        # =========================

        P_bat = opti.variable(self.N)

        P_h2 = opti.variable(self.N)

        SOC = opti.variable(self.N + 1)

        LOH = opti.variable(self.N + 1)

        # =========================
        # Parâmetros
        # =========================

        SOC_init = opti.parameter()

        LOH_init = opti.parameter()

        P_net = opti.parameter(self.N)

        # =========================
        # Pesos
        # =========================

        W_grid = 1.0

        W_soc = 100.0

        W_loh = 50.0

        W_bat = 0.001

        W_h2 = 0.001

        SOC_ref = 0.8

        LOH_ref = 0.8

        # =========================
        # Condições iniciais
        # =========================

        opti.subject_to(
            SOC[0] == SOC_init
        )

        opti.subject_to(
            LOH[0] == LOH_init
        )

        # =========================
        # Função custo
        # =========================

        cost = 0

        for k in range(self.N):

            P_grid = (
                P_net[k]
                - P_bat[k]
                - P_h2[k]
            )

            # =====================
            # Dinâmica bateria
            # =====================

            soc_next = (
                SOC[k]
                + (
                    P_bat[k]
                    * self.dt
                    / self.battery_capacity_ws
                )
            )

            opti.subject_to(
                SOC[k + 1] == soc_next
            )

            # =====================
            # Dinâmica hidrogênio
            # =====================

            loh_next = (
                LOH[k]
                + (
                    P_h2[k]
                    * self.dt
                    / self.hydrogen_capacity_ws
                )
            )

            opti.subject_to(
                LOH[k + 1] == loh_next
            )

            # =====================
            # Limites
            # =====================

            opti.subject_to(
                SOC[k + 1] >= 0.2
            )

            opti.subject_to(
                SOC[k + 1] <= 0.9
            )

            opti.subject_to(
                LOH[k + 1] >= 0.2
            )

            opti.subject_to(
                LOH[k + 1] <= 0.9
            )

            opti.subject_to(
                P_bat[k] >= -3000
            )

            opti.subject_to(
                P_bat[k] <= 3000
            )

            opti.subject_to(
                P_h2[k] >= -3000
            )

            opti.subject_to(
                P_h2[k] <= 3000
            )

            # =====================
            # Custo
            # =====================

            cost += (
                W_grid
                * (P_grid ** 2)
            )

            cost += (
                W_soc
                * (
                    (SOC[k + 1] - SOC_ref) ** 2
                )
            )

            cost += (
                W_loh
                * (
                    (LOH[k + 1] - LOH_ref) ** 2
                )
            )

            cost += (
                W_bat
                * (P_bat[k] ** 2)
            )

            cost += (
                W_h2
                * (P_h2[k] ** 2)
            )

        opti.minimize(cost)

        opts = {
            "ipopt.print_level": 0,
            "print_time": 0
        }

        opti.solver("ipopt", opts)

        self.opti = opti

        self.P_bat = P_bat

        self.P_h2 = P_h2

        self.SOC = SOC

        self.LOH = LOH

        self.SOC_init = SOC_init

        self.LOH_init = LOH_init

        self.P_net = P_net

    def solve(
        self,
        soc_init,
        loh_init,
        p_net_forecast
    ):

        self.opti.set_value(
            self.SOC_init,
            soc_init
        )

        self.opti.set_value(
            self.LOH_init,
            loh_init
        )

        self.opti.set_value(
            self.P_net,
            p_net_forecast
        )

        sol = self.opti.solve()

        p_bat = sol.value(self.P_bat)

        p_h2 = sol.value(self.P_h2)

        return (
            p_bat[0],
            p_h2[0]
        )