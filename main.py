import numpy as np
import matplotlib.pyplot as plt
from src.models.wind import WindGenerator
from src.api.wind_api import get_small_wind_forecast 
from src.api.weather_api import get_real_vs_forecast
from src.analytics.metrics import MicrogridMetrics
from src.config.settings import SimulationConfig
from src.simulation.simulator import MicrogridSimulator1
from src.simulation.economic_simulator import MicrogridSimulator2
from src.analytics.plots import plot_results
from src.data.simulation_data import (
    generate_time_vector,
    interpolate_signal,
    smooth_signal,
    generate_demand_profile,
    generate_tariff_profile
)

# Setup 
sim_config = SimulationConfig()
t_sim = generate_time_vector()

# Search for solar data
data = get_real_vs_forecast(start_date="2025-02-01", days=7)
solar_forecast = np.array(data["forecast"])
solar_real = np.array(data["actual"])

# Interpolation and smoothness
solar_forecast = smooth_signal(interpolate_signal(solar_forecast, t_sim))
solar_real = smooth_signal(interpolate_signal(solar_real, t_sim))

# Wind generation
wind_data = get_small_wind_forecast(days=7)
v_wind_forecast = wind_data["v_wind"].values
v_wind_interp = interpolate_signal(v_wind_forecast, t_sim)

wind_gen = WindGenerator(rated_power=4000)
wind_power_forecast = wind_gen.get_power(v_wind_interp)

rng = np.random.default_rng(123)
wind_power_real = wind_power_forecast + rng.standard_normal(len(t_sim)) * 50
wind_power_real = np.clip(wind_power_real, 0, 4000)

# Demand and power balance
demand = generate_demand_profile(t_sim)

generation_forecast = (solar_forecast + wind_power_forecast)
generation_real = (solar_real + wind_power_real)
p_net_forecast = (generation_forecast - demand)
p_net_real = (generation_real - demand)

# Tariff
# Scenario 1: Economic MPC (dinamic tariff with peak time)
tariff = generate_tariff_profile(t_sim)

# Scenario 2: Simple MPC (no tariff)
# tariff = np.ones_like(t_sim) * 1.0

# MPC simulation
simulator = MicrogridSimulator2()

results = simulator.run(
    p_net_real=p_net_real,
    p_net_forecast=p_net_forecast,
    tariff_profile=tariff,
    mode="forecast"
)

# Metrics and visualization
metrics_calculator = MicrogridMetrics(
    dt=sim_config.ts, 
    soc_ref=0.8, 
    loh_ref=0.5
)

metrics = metrics_calculator.calculate(results)
metrics_calculator.report(metrics)

plot_results(
    results=results,
    t=t_sim,
    demand=demand,
    generation=generation_real
)