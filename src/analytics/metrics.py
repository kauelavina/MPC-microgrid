import numpy as np
import pandas as pd

class MicrogridMetrics:
    def __init__(self, dt, soc_ref=0.8, loh_ref=0.5):
        self.dt = dt  # ts em segundos
        self.soc_ref = soc_ref
        self.loh_ref = loh_ref

    def calculate(self, results):
        """
        Recebe o dicionário 'results' do simulador e calcula KPIs.
        """
        # Extração dos dados
        p_bat = results["p_bat"]
        p_grid = results["p_grid"]
        p_fc = results["p_fc"]
        p_el = results["p_el"]
        soc = results["soc"]
        loh = results["loh"]

        # 1. ENERGIA COMPRADA (kWh)
        # P_grid < 0 significa que a rede está fornecendo energia para a microrrede
        p_bought = np.maximum(-p_grid, 0)
        energy_bought_kwh = np.sum(p_bought) * (self.dt / 3600) / 1000

        # 2. ESTRESSE (RMS das variações bruscas / Esforço de controle)
        # Calculamos a diferença entre passos consecutivos (diff)
        stress_bat = np.sqrt(np.mean(np.diff(p_bat)**2))
        stress_grid = np.sqrt(np.mean(np.diff(p_grid)**2))
        stress_total = stress_bat + stress_grid

        # 3. SEGUIMENTO DE REFERÊNCIA (RMSE - Root Mean Square Error)
        error_soc = np.sqrt(np.mean((soc - self.soc_ref)**2))
        error_loh = np.sqrt(np.mean((loh - self.loh_ref)**2))

        # 4. CUSTO TOTAL (Baseado na sua função custo do MPC)
        # Recriando a lógica ponderada para fins de análise
        w_grid, w_soc, w_loh = 1.0, 50.0, 20.0
        cost_total = (
            w_grid * np.mean((p_grid/1000)**2) +
            w_soc * np.mean((soc - self.soc_ref)**2) +
            w_loh * np.mean((loh - self.loh_ref)**2)
        )

        return {
            "energy_bought_kwh": energy_bought_kwh,
            "stress_bat_rms": stress_bat,
            "stress_grid_rms": stress_grid,
            "stress_total": stress_total,
            "error_soc_rmse": error_soc,
            "error_loh_rmse": error_loh,
            "cost_total_objective": cost_total,
            "final_soc": soc[-1],
            "final_loh": loh[-1]
        }

    def report(self, metrics):
        """Imprime um relatório formatado similar ao seu fprintf do MATLAB."""
        print("-" * 40)
        print(f"{'MÉTRICA':<25} | {'VALOR':<10}")
        print("-" * 40)
        print(f"{'Custo Total Objetivo':<25} | {metrics['cost_total_objective']:.2e}")
        print(f"{'Energia Comprada':<25} | {metrics['energy_bought_kwh']:.2f} kWh")
        print(f"{'Estresse Bat (RMS)':<25} | {metrics['stress_bat_rms']:.2f} W")
        print(f"{'Estresse Rede (RMS)':<25} | {metrics['stress_grid_rms']:.2f} W")
        print(f"{'ESTRESSE TOTAL':<25} | {metrics['stress_total']:.2f} W")
        print(f"{'Erro Médio SOC':<25} | {metrics['error_soc_rmse']:.4f}")
        print(f"{'Erro Médio LOH':<25} | {metrics['error_loh_rmse']:.4f}")
        print(f"{'SOC Final':<25} | {metrics['final_soc']*100:.1f}%")
        print(f"{'LOH Final':<25} | {metrics['final_loh']*100:.1f}%")
        print("-" * 40)