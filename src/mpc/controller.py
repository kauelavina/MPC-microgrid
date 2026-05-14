import casadi as ca

class MPCController:

    def __init__(self, horizon, dt, battery_capacity_kwh, hydrogen_capacity_kwh):

        self.N = horizon
        self.dt = dt

        self.battery_capacity_wh = (battery_capacity_kwh * 1000)
        self.hydrogen_capacity_wh = (hydrogen_capacity_kwh * 1000)

        self.B_bat = (dt /(self.battery_capacity_wh * 3600))

        self.B_h2 = (dt /(self.hydrogen_capacity_wh * 3600))
        self._build_problem()

    def _build_problem(self):

        opti = ca.Opti()

        # Variáveis

        P_bat = opti.variable(self.N)
        P_el = opti.variable(self.N)
        P_fc = opti.variable(self.N)
        SOC = opti.variable(self.N + 1)
        LOH = opti.variable(self.N + 1)

        # Parâmetros

        SOC_init = opti.parameter()
        LOH_init = opti.parameter()
        P_net = opti.parameter(self.N)

        # Pesos

        W_grid = 1.0
        W_soc = 50.0
        W_loh = 20.0
        W_control = 0.001

        SOC_ref = 0.80
        LOH_ref = 0.50

        # Condições iniciais

        opti.subject_to(SOC[0] == SOC_init)
        opti.subject_to(LOH[0] == LOH_init)

        # Função custo

        cost = 0
        for k in range(self.N):

            # balanço potência
            P_grid = (
                P_net[k]
                - P_bat[k]
                - P_fc[k]
                + P_el[k]
            )

            # dinâmica bateria
            soc_next = (SOC[k] + self.B_bat * P_bat[k])

            # dinâmica hidrogênio
            loh_next = (LOH[k]+ self.B_h2 * (0.7 * P_el[k]- (P_fc[k] / 0.5)))

            opti.subject_to(SOC[k + 1] == soc_next)

            opti.subject_to(LOH[k + 1] == loh_next)

            # limites SOC
            opti.subject_to(SOC[k + 1] >= 0.2)

            opti.subject_to(SOC[k + 1] <= 0.9)

            # limites LOH
            opti.subject_to(LOH[k + 1] >= 0.1)

            opti.subject_to(
                LOH[k + 1] <= 0.95
            )

            # bateria
            opti.subject_to(
                P_bat[k] >= -3000
            )

            opti.subject_to(
                P_bat[k] <= 3000
            )

            # eletrólise
            opti.subject_to(
                P_el[k] >= 0
            )

            opti.subject_to(
                P_el[k] <= 2000
            )

            # fuel cell
            opti.subject_to(
                P_fc[k] >= 0
            )

            opti.subject_to(
                P_fc[k] <= 2000
            )

            # =========================
            # custo
            # =========================

            cost += (
                W_grid *
                (P_grid / 1000) ** 2
            )

            cost += (
                W_soc *
                (SOC[k + 1] - SOC_ref) ** 2
            )

            cost += (
                W_loh *
                (LOH[k + 1] - LOH_ref) ** 2
            )

            cost += (
                W_control *
                (
                    (P_bat[k] / 1000) ** 2
                    + (P_el[k] / 1000) ** 2
                    + (P_fc[k] / 1000) ** 2
                )
            )

        opti.minimize(cost)

        # =========================
        # Initial guess
        # =========================

        opti.set_initial(P_bat, 0)
        opti.set_initial(P_el, 0)
        opti.set_initial(P_fc, 0)

        opti.set_initial(SOC, 0.5)
        opti.set_initial(LOH, 0.5)

        # =========================
        # Solver
        # =========================

        opts = {
            "ipopt.print_level": 0,
            "print_time": 0,
            "ipopt.max_iter": 500,
            "ipopt.tol": 1e-4,
            "ipopt.acceptable_tol": 1e-3
        }

        opti.solver(
            "ipopt",
            opts
        )

        self.opti = opti

        self.P_bat = P_bat
        self.P_el = P_el
        self.P_fc = P_fc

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

        return {
            "p_bat": sol.value(self.P_bat[0]),
            "p_el": sol.value(self.P_el[0]),
            "p_fc": sol.value(self.P_fc[0])
        }