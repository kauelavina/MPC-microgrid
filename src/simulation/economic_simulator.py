import sys
import os

# Adiciona a raiz do projeto (mpc_microgrid) ao caminho de busca do Python
root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if root_path not in sys.path:
    sys.path.insert(0, root_path)
    
import numpy as np
from src.mpc.economic_controller import MPCController
from src.config.settings import (
    SimulationConfig,
    BatteryRealConfig,
    HydrogenRealConfig
)


class MicrogridSimulator2:

    def __init__(self):

        sim_config = SimulationConfig()
        battery_config = BatteryRealConfig()
        hydrogen_config = HydrogenRealConfig()
        self.dt = sim_config.ts
        self.horizon = sim_config.horizon

        # Battery
        self.soc_min = battery_config.soc_min
        self.soc_max = battery_config.soc_max
        self.battery_capacity_kwh = (battery_config.capacity_kwh)
        self.B_bat = (self.dt / (self.battery_capacity_kwh * 1000 * 3600))
        self.soc_init = 0.3

        # Hydrogen
        self.loh_min = hydrogen_config.loh_min
        self.loh_max = hydrogen_config.loh_max
        self.h2_capacity_kwh = (hydrogen_config.capacity_kwh)
        self.B_h2 = (self.dt / (self.h2_capacity_kwh * 1000 * 3600))
        self.loh_init = 0.3

        # MPC controller

        self.controller = MPCController(
            horizon=self.horizon,
            dt=self.dt,
            battery_capacity_kwh=(self.battery_capacity_kwh),
            hydrogen_capacity_kwh=(self.h2_capacity_kwh)
        )

    def run(self, p_net_real, p_net_forecast, tariff_profile, mode="forecast"):
        n_steps = len(p_net_real)
        soc, loh = self.soc_init, self.loh_init
        results = {k: [] for k in ["soc", "loh", "p_bat", "p_fc", "p_el", "p_grid"]}

        for k in range(n_steps - self.horizon):
            # cut the tariff for the horizon N
            tariff_horizon = tariff_profile[k : k + self.horizon]

            if mode == "blind":
                p_net_horizon = np.full(self.horizon, p_net_real[k])
            else:
                p_net_horizon = p_net_forecast[k : k + self.horizon]

            control = self.controller.solve(
                soc_init=soc,
                loh_init=loh,
                p_net_forecast=p_net_horizon,
                tariff_horizon=tariff_horizon
            )
            p_bat, p_el, p_fc = control["p_bat"], control["p_el"], control["p_fc"]

            # Real power balance
            p_grid = p_net_real[k] - p_bat - p_fc + p_el

            # States update
            soc = np.clip(soc + self.B_bat * p_bat, self.soc_min, self.soc_max)
            loh = np.clip(loh + self.B_h2 * (0.7 * p_el - (1 / 0.55) * p_fc), 
                          self.loh_min, self.loh_max)

            # Storage
            results["soc"].append(soc)
            results["loh"].append(loh)
            results["p_bat"].append(p_bat)
            results["p_fc"].append(p_fc)
            results["p_el"].append(p_el)
            results["p_grid"].append(p_grid)

        return {key: np.array(val) for key, val in results.items()}