import numpy as np
import matplotlib.pyplot as plt
from src.models.wind import WindGenerator
from src.api.wind_api import get_small_wind_forecast 
from src.api.weather_api import get_real_vs_forecast
from src.analytics.metrics import MicrogridMetrics
from src.config.settings import SimulationConfig
from src.data.simulation_data import (
    generate_time_vector,
    interpolate_signal,
    smooth_signal,
    generate_demand_profile,
    generate_tariff_profile
)
from src.simulation.simulator import MicrogridSimulator
from src.analytics.plots import plot_results

# =========================================
# 1. BUSCA DADOS SOLARES
# =========================================

data = get_real_vs_forecast(start_date="2025-02-01", days=7)

solar_forecast = np.array(data["forecast"])
solar_real = np.array(data["actual"])


# =========================================
# 2. GERA TEMPO DE SIMULAÇÃO
# =========================================

t_sim = generate_time_vector()

# =========================================
# 3. INTERPOLAÇÃO
# =========================================

solar_forecast = interpolate_signal(solar_forecast, t_sim)

solar_real = interpolate_signal(solar_real, t_sim)


# =========================================
# 4. SUAVIZAÇÃO
# =========================================

solar_forecast = smooth_signal(solar_forecast)

solar_real = smooth_signal(solar_real)

# =========================================
# GERAÇÃO EÓLICA
# =========================================

# 1. Busca dados de velocidade (m/s) da API
wind_data = get_small_wind_forecast(days=7)
v_wind_forecast = wind_data["v_wind"].values

# 2. Interpolação: A API manda de 1h em 1h, precisamos de 1min em 1min
v_wind_interp = interpolate_signal(v_wind_forecast, t_sim)

# 3. Instancia o modelo e converte velocidade para potência (W)
wind_gen = WindGenerator(rated_power=4000)
wind_power_forecast = wind_gen.get_power(v_wind_interp)

# 4. Para o 'real', vamos adicionar um ruído sobre a previsão (enquanto não houver sensor)
rng = np.random.default_rng(123)
wind_power_real = wind_power_forecast + rng.standard_normal(len(t_sim)) * 50
wind_power_real = np.clip(wind_power_real, 0, 4000)

# PLOT

fig, ax1 = plt.subplots(figsize=(12, 6))

# Plot da Velocidade do Vento (Eixo Y1)
ax1.set_xlabel('Tempo (segundos)')
ax1.set_ylabel('Velocidade do Vento (m/s)', color='tab:blue')
ax1.plot(t_sim, v_wind_interp, color='tab:blue', alpha=0.5, label='Velocidade (m/s)')
ax1.tick_params(axis='y', labelcolor='tab:blue')
ax1.grid(True, alpha=0.3)

# Cria um segundo eixo para a Potência
ax2 = ax1.twinx()
ax2.set_ylabel('Potência Gerada (W)', color='tab:red')
ax2.plot(t_sim, wind_power_forecast, color='tab:red', linewidth=2, label='Potência (W)')
ax2.tick_params(axis='y', labelcolor='tab:red')

# Adiciona linhas de referência para o modelo físico
ax1.axhline(y=wind_gen.v_cut_in, color='gray', linestyle='--', label='Cut-in')
ax1.axhline(y=wind_gen.v_rated, color='green', linestyle='--', label='Rated Speed')

plt.title('Análise de Geração Eólica: Velocidade vs Potência (Modelo Físico)')
fig.tight_layout()
plt.show()

# 5. DEMANDA

demand = generate_demand_profile(t_sim)

# 6. P_NET

generation_forecast = (solar_forecast + wind_power_forecast)
generation_real = (solar_real + wind_power_real)
p_net_forecast = (generation_forecast - demand)
p_net_real = (generation_real - demand)

# =========================================
# 7. TARIFA
# =========================================

tariff = generate_tariff_profile(t_sim)

# =========================================
# 8. SIMULAÇÃO MPC
# =========================================

simulator = MicrogridSimulator()

results = simulator.run(p_net_forecast=p_net_forecast, p_net_real=p_net_real)

# =========================================
# 9. PLOTS
# =========================================

sim_config = SimulationConfig()

metrics_calculator = MicrogridMetrics(
    dt=sim_config.ts, 
    soc_ref=0.8, 
    loh_ref=0.5
)

# Calcula e exibe
metrics = metrics_calculator.calculate(results)
metrics_calculator.report(metrics)

plot_results(
    results=results,
    t=t_sim,
    demand=demand,
    generation=generation_real
)
