import numpy as np

from src.mpc.controller import MPCController

from src.config.settings import (
    SimulationConfig,
    BatteryConfig,
    HydrogenConfig
)


class MicrogridSimulator:

    def __init__(self):

        sim_config = SimulationConfig()

        battery_config = BatteryConfig()

        hydrogen_config = HydrogenConfig()

        self.dt = sim_config.ts

        self.horizon = sim_config.horizon

        # =====================================
        # BATERIA
        # =====================================

        self.soc_init = battery_config.soc_init

        self.soc_min = battery_config.soc_min

        self.soc_max = battery_config.soc_max

        self.battery_capacity_kwh = (
            battery_config.capacity_kwh
        )

        self.B_bat = (
            self.dt /
            (
                self.battery_capacity_kwh
                * 1000
                * 3600
            )
        )

        # =====================================
        # HIDROGÊNIO
        # =====================================

        self.loh_init = hydrogen_config.h2_init
        self.loh_min = hydrogen_config.h2_min
        self.loh_max = hydrogen_config.h2_max
        self.h2_capacity_kwh = (hydrogen_config.capacity_kwh)

        self.B_h2 = (self.dt / (self.h2_capacity_kwh * 1000 * 3600))

        # =====================================
        # CONTROLADOR MPC
        # =====================================

        self.controller = MPCController(
            horizon=self.horizon,
            dt=self.dt,
            battery_capacity_kwh=(
                self.battery_capacity_kwh
            ),
            hydrogen_capacity_kwh=(
                self.h2_capacity_kwh
            )
        )

    def run(self, p_net_real, p_net_forecast=None, mode="forecast"):
        """
        Executa a simulação.
        Modes: 
        - 'forecast': Usa o vetor p_net_forecast fornecido.
        - 'blind': Ignora previsões e assume P_net constante no horizonte.
        """
        n_steps = len(p_net_real)
        soc, loh = self.soc_init, self.loh_init
        
        # Históricos
        results = {k: [] for k in ["soc", "loh", "p_bat", "p_fc", "p_el", "p_grid"]}

        for k in range(n_steps - self.horizon):
            # LÓGICA DE PREVISÃO
            if mode == "blind":
                # Persistência: P_net(k) repetido N vezes
                p_net_horizon = np.full(self.horizon, p_net_real[k])
            else:
                # Usa a previsão (API ou Oráculo)
                p_net_horizon = p_net_forecast[k : k + self.horizon]

            # Solução do MPC
            control = self.controller.solve(
                soc_init=soc,
                loh_init=loh,
                p_net_forecast=p_net_horizon
            )

            p_bat, p_el, p_fc = control["p_bat"], control["p_el"], control["p_fc"]

            # Balanço de Potência Real
            p_grid = p_net_real[k] - p_bat - p_fc + p_el

            # Atualização de Estados (Dinâmica Discreta)
            soc = np.clip(soc + self.B_bat * p_bat, self.soc_min, self.soc_max)
            loh = np.clip(loh + self.B_h2 * (0.7 * p_el - (1 / 0.55) * p_fc), 
                          self.loh_min, self.loh_max)

            # Armazenamento
            results["soc"].append(soc)
            results["loh"].append(loh)
            results["p_bat"].append(p_bat)
            results["p_fc"].append(p_fc)
            results["p_el"].append(p_el)
            results["p_grid"].append(p_grid)

        return {key: np.array(val) for key, val in results.items()}