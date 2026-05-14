import numpy as np
import pandas as pd

from scipy.interpolate import interp1d
from scipy.ndimage import gaussian_filter1d

from src.config.settings import SimulationConfig


sim_config = SimulationConfig()


def create_time_vector():

    total_time = (
        sim_config.n_days
        * sim_config.secs_per_day
    )

    t_sim = np.arange(
        0,
        total_time,
        sim_config.ts
    )

    return t_sim


def interpolate_series(hourly_values):

    n_hourly = len(hourly_values)

    t_hourly = np.arange(
        0,
        n_hourly * 3600,
        3600
    )

    t_sim = create_time_vector()

    interpolator = interp1d(
        t_hourly,
        hourly_values,
        kind="linear",
        fill_value="extrapolate"
    )

    interpolated = interpolator(t_sim)

    return interpolated


def smooth_series(values, sigma=5):

    smoothed = gaussian_filter1d(
        values,
        sigma=sigma
    )

    return smoothed


def build_solar_dataframe(
    solar_forecast,
    solar_actual
):

    t_sim = create_time_vector()

    solar_forecast_interp = interpolate_series(
        solar_forecast
    )

    solar_actual_interp = interpolate_series(
        solar_actual
    )

    solar_forecast_smooth = smooth_series(
        solar_forecast_interp
    )

    solar_actual_smooth = smooth_series(
        solar_actual_interp
    )

    df = pd.DataFrame({
        "time_s": t_sim,
        "solar_forecast_w": solar_forecast_smooth,
        "solar_actual_w": solar_actual_smooth
    })

    return df