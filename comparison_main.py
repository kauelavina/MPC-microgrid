import numpy as np
import matplotlib.pyplot as plt
from src.config.settings import SimulationConfig
from src.simulation.simulator import MicrogridSimulator1
from src.analytics.metrics import MicrogridMetrics
from src.api.wind_api import get_small_wind_forecast
# from src.api.weather_api import get_real_vs_forecast
from src.api.new.get_matlab_prediction import get_real_vs_forecast
from src.models.wind import WindGenerator
from src.analytics.comparison_plot import plot_comparison
from src.data.simulation_data import (
    generate_time_vector, interpolate_signal, smooth_signal, 
    generate_demand_profile
)

# 1. SETUP INICIAL
sim_config = SimulationConfig()
t_sim = generate_time_vector()
wind_gen = WindGenerator(rated_power=4000)

# 2. PREPARAÇÃO DE DADOS (Solar e Eólica)
# dataas: "2025-02-01", "2025-09-05"
solar_data = get_real_vs_forecast(start_date="2025-09-05", days=7)
s_forecast = smooth_signal(interpolate_signal(np.array(solar_data["forecast"]), t_sim))
s_real = smooth_signal(interpolate_signal(np.array(solar_data["actual"]), t_sim))

wind_data = get_small_wind_forecast(days=7)
v_wind = interpolate_signal(wind_data["v_wind"].values, t_sim)
w_power = wind_gen.get_power(v_wind)

demand = generate_demand_profile(t_sim)

# P_NET FINAL (W)
generation_real = (s_real + w_power)
p_net_real = generation_real - demand
p_net_forecast_api = (s_forecast + w_power) - demand

# 3. EXECUÇÃO DOS CENÁRIOS
sim = MicrogridSimulator1()

print("Rodando cenário: API Forecast...")
res_api = sim.run(p_net_real=p_net_real, p_net_forecast=p_net_forecast_api, mode="forecast")

print("Rodando cenário: Oráculo...")
res_oracle = sim.run(p_net_real=p_net_real, p_net_forecast=p_net_real, mode="forecast")

print("Rodando cenário: Cego (Persistência)...")
res_blind = sim.run(p_net_real=p_net_real, mode="blind")

# 4. MÉTRICAS E RELATÓRIO
metrics = MicrogridMetrics(dt=sim_config.ts)
print("\n" + "="*40)
print("ANÁLISE COMPARATIVA DE DESEMPENHO")
print("="*40)

for name, res in [("ORÁCULO", res_oracle), ("API FORECAST", res_api), ("CEGO", res_blind)]:
    kpis = metrics.calculate(res)
    print(f"\n>>> CONTROLADOR: {name}")
    metrics.report(kpis)

# 5. VISUALIZAÇÃO
plt.figure(figsize=(12, 6))
plt.plot(res_oracle["soc"], label="SOC (Oráculo - Ideal)", linewidth=2, color='black')
plt.plot(res_api["soc"], label="SOC (API - Realista)", linestyle="--", color='blue')
plt.plot(res_blind["soc"], label="SOC (Cego - Persistência)", linestyle=":", color='red')
plt.axhline(y=0.8, color='gray', linestyle='--', alpha=0.5, label="Referência")
plt.title("Impacto da Qualidade da Previsão no SOC da Bateria")
plt.ylabel("State of Charge")
plt.legend()
plt.grid(True, alpha=0.3)
plt.show()

comparativo = {
    "ORÁCULO": res_oracle,
    "API FORECAST": res_api,
    "CEGO": res_blind
}

# Chame a nova função
plot_comparison(comparativo, t_sim, demand, generation_real)