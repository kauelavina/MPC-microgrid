class HydrogenSystem:

    def __init__(self):

        # =========================
        # Tanque
        # =========================

        self.loh_init = 0.25

        self.loh_min = 0.20

        self.loh_max = 0.90

        self.loh_ref = 0.80

        # =========================
        # Capacidade energética
        # =========================

        self.capacity_wh = 30500

        self.capacity_ws = (
            self.capacity_wh * 3600
        )

        # =========================
        # Potências
        # =========================

        self.p_h2_max = 3000

        self.p_h2_min = -3000

        # =========================
        # Eficiência simplificada
        # =========================

        self.eta_charge = 0.75

        self.eta_discharge = 0.55

    def update_loh(
        self,
        loh,
        p_h2,
        dt
    ):

        if p_h2 >= 0:

            delta = (
                p_h2
                * self.eta_charge
                * dt
                / self.capacity_ws
            )

        else:

            delta = (
                p_h2
                / self.eta_discharge
                * dt
                / self.capacity_ws
            )

        loh_next = loh + delta

        loh_next = max(
            self.loh_min,
            min(
                self.loh_max,
                loh_next
            )
        )

        return loh_next