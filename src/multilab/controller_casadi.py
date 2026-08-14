import casadi as ca
import numpy as np

class MPCController:

    def __init__(self, horizon, dt, battery_capacity_kwh, hydrogen_capacity_kwh):
        self.N = horizon
        self.dt = dt

        self.battery_capacity_wh = (battery_capacity_kwh * 1000)
        self.hydrogen_capacity_wh = (hydrogen_capacity_kwh * 1000)

        self.B_bat = (dt /(self.battery_capacity_wh * 3600))
        self.B_h2 = (dt /(self.hydrogen_capacity_wh * 3600))
        
        self._build()

    def _build(self):
        opti = ca.Opti()

        # variáveis
        P_bat = opti.variable(self.N)
        P_el = opti.variable(self.N)
        P_fc = opti.variable(self.N)
        SOC = opti.variable(self.N + 1)
        LOH = opti.variable(self.N + 1)
        
        # variáveis de folga
        slack_up = opti.variable(self.N + 1)
        slack_down = opti.variable(self.N + 1)

        SOC_init = opti.parameter()
        LOH_init = opti.parameter()
        P_net = opti.parameter(self.N)
        Tariff = opti.parameter(self.N) 

        # pesos
        W_grid_base = 5.0
        W_soc = 50.0
        W_loh = 20.0
        
        # penalidade linear
        W_slack_L1 = 1e5  
        W_slack_L2 = 1e4  
        
        SOC_ref = 0.80
        LOH_ref = 0.50

        # ponto inicial
        opti.subject_to(SOC[0] == SOC_init)
        opti.subject_to(LOH[0] == LOH_init)
        
        opti.subject_to(slack_up >= 0)
        opti.subject_to(slack_down >= 0)

        cost = 0
        for k in range(self.N):
            # balanço de potência
            P_grid = (P_net[k] - P_bat[k] - P_fc[k] + P_el[k])

            # dinâmicas
            soc_next = (SOC[k] + self.B_bat * P_bat[k])
            loh_next = (LOH[k]+ self.B_h2 * (0.7 * P_el[k]- (P_fc[k] / 0.5)))

            opti.subject_to(SOC[k + 1] == soc_next)
            opti.subject_to(LOH[k + 1] == loh_next)

            # restrições soft
            opti.subject_to(SOC[k + 1] - slack_up[k + 1] <= 0.9)
            opti.subject_to(SOC[k + 1] + slack_down[k + 1] >= 0.2)

            # restrições H2 (hard)
            opti.subject_to(LOH[k + 1] >= 0.1)
            opti.subject_to(LOH[k + 1] <= 0.95)
            opti.subject_to(P_el[k] == 0)
            opti.subject_to(P_fc[k] == 0)

            # limites físicos da bateria
            opti.subject_to(P_bat[k] >= -3000)
            opti.subject_to(P_bat[k] <= 3000)

            # função custo econômica
            cost += (W_grid_base * Tariff[k] * (P_grid / 1000)**2)
            cost += (W_soc * (SOC[k+1] - SOC_ref)**2)
            cost += (W_loh * (LOH[k+1] - LOH_ref)**2)
            
            # custo das duas folgas
            cost += W_slack_L1 * (slack_up[k+1] + slack_down[k+1])
            cost += W_slack_L2 * (slack_up[k+1]**2 + slack_down[k+1]**2)

        opti.minimize(cost)
        self.Tariff = Tariff

        # chute inicial
        opti.set_initial(P_bat, 0)
        opti.set_initial(P_el, 0)
        opti.set_initial(P_fc, 0)
        opti.set_initial(SOC, 0.5)
        opti.set_initial(LOH, 0.5)
        opti.set_initial(slack_up, 0)
        opti.set_initial(slack_down, 0)

        # solver config
        opts = {
            "ipopt.print_level": 0,
            "print_time": 0,
            "ipopt.max_iter": 500,
            "ipopt.tol": 1e-4,
            "ipopt.acceptable_tol": 1e-3
        }
        opti.solver("ipopt", opts)
        
        self.opti = opti
        self.P_bat = P_bat
        self.P_el = P_el
        self.P_fc = P_fc
        self.SOC = SOC
        self.LOH = LOH
        
        # salva as folgas
        self.slack_up = slack_up
        self.slack_down = slack_down
        
        self.SOC_init = SOC_init
        self.LOH_init = LOH_init
        self.P_net = P_net

    def solve(self, soc_init, loh_init, p_net_forecast, tariff_horizon):
        self.opti.set_value(self.SOC_init, soc_init)
        self.opti.set_value(self.LOH_init, loh_init)
        self.opti.set_value(self.P_net, p_net_forecast)
        self.opti.set_value(self.Tariff, tariff_horizon)

        sol = self.opti.solve()
        
        return {
            "p_bat": sol.value(self.P_bat),
            "p_el": sol.value(self.P_el),
            "p_fc": sol.value(self.P_fc),
            "soc": sol.value(self.SOC),
            "slack_up": sol.value(self.slack_up),
            "slack_down": sol.value(self.slack_down)
        }