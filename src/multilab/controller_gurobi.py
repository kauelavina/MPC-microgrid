import os
import numpy as np
import cvxpy as cp

# gurobi license
os.environ["GRB_LICENSE_FILE"] = r"C:\Users\kauel\vscode projects\gurobi.lic"

class MPCGurobiController:
    def __init__(self, horizon, dt, battery_capacity_kwh, hydrogen_capacity_kwh):
        self.N = horizon
        self.dt = dt

        self.battery_capacity_wh = (battery_capacity_kwh * 1000)
        self.hydrogen_capacity_wh = (hydrogen_capacity_kwh * 1000)

        # storages capacity
        self.B_bat = (dt / (self.battery_capacity_wh * 3600))
        self.B_h2 = (dt / (self.hydrogen_capacity_wh * 3600))

    def solve(self, soc_init, loh_init, p_net_forecast, tariff_horizon):
        # format the entries as numpy arrays
        P_net = np.array(p_net_forecast)[:self.N]
        Tariff = np.array(tariff_horizon)[:self.N]

        # otimization variables definition in CVXPY
        P_bat = cp.Variable(self.N, name="P_bat")
        P_el = cp.Variable(self.N, name="P_el")
        P_fc = cp.Variable(self.N, name="P_fc")
        
        # states (N+1 including initial state)
        SOC = cp.Variable(self.N + 1, name="SOC")
        LOH = cp.Variable(self.N + 1, name="LOH")
        
        # slack variables
        slack_up = cp.Variable(self.N + 1, nonneg=True, name="slack_up")
        slack_down = cp.Variable(self.N + 1, nonneg=True, name="slack_down")

        # parameters and weights
        W_grid_base = 5.0
        W_soc = 50.0
        W_loh = 20.0
        W_slack_L1 = 1e5  
        W_slack_L2 = 1e4  
        
        SOC_ref = 0.80
        LOH_ref = 0.50

        # constraints
        constraints = [
            # initial conditions
            SOC[0] == soc_init,
            LOH[0] == loh_init,
            slack_up[0] == 0,
            slack_down[0] == 0
        ]

        # dynamics
        constraints.extend([
            SOC[1:] == SOC[:-1] + self.B_bat * P_bat,
            LOH[1:] == LOH[:-1] + self.B_h2 * (0.7 * P_el - (P_fc / 0.5))
        ])

        # physical and operational constraints
        constraints.extend([
            # battery soft constraints
            SOC[1:] - slack_up[1:] <= 0.9,
            SOC[1:] + slack_down[1:] >= 0.2,
            
            # battery physical constraints
            P_bat >= -3000,
            P_bat <= 3000,
            
            # h2 constraints
            LOH[1:] >= 0.1,
            LOH[1:] <= 0.95,
            
            # fuel cell and electrolyzer constraints
            P_el == 0,
            P_fc == 0
        ])

        # cost function building
        # grid power balance
        P_grid = P_net - P_bat - P_fc + P_el

        cost = 0
        # financial grid cost
        cost += cp.sum(cp.multiply(W_grid_base * Tariff, cp.square(P_grid / 1000.0)))
        
        # reference following
        cost += W_soc * cp.sum_squares(SOC[1:] - SOC_ref)
        cost += W_loh * cp.sum_squares(LOH[1:] - LOH_ref)
        
        # slack variables
        cost += W_slack_L1 * cp.sum(slack_up[1:] + slack_down[1:])
        cost += W_slack_L2 * cp.sum_squares(slack_up[1:]) + W_slack_L2 * cp.sum_squares(slack_down[1:])

        # gurobi
        prob = cp.Problem(cp.Minimize(cost), constraints)
        
        try:
            # calls gurobi with CVXPY parameters
            prob.solve(solver=cp.GUROBI)
            
            if prob.status not in [cp.OPTIMAL, cp.OPTIMAL_INACCURATE]:
                raise Exception(f"Status da otimização: {prob.status}")
                
        except Exception as e:
            raise RuntimeError(f"Gurobi falhou: {e}")

        # results extraction as array
        return {
            "p_bat": P_bat.value,
            "p_el": P_el.value,
            "p_fc": P_fc.value,
            "soc": SOC.value,
            "slack_up": slack_up.value,
            "slack_down": slack_down.value
        }