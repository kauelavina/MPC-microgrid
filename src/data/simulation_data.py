import numpy as np

from scipy.interpolate import interp1d
from scipy.ndimage import gaussian_filter1d

from src.config.settings import SimulationConfig


sim_config = SimulationConfig()


def generate_time_vector():

    total_time = (
        sim_config.n_days *
        sim_config.secs_per_day
    )

    return np.arange(
        0,
        total_time,
        sim_config.ts
    )


def interpolate_signal(signal, t_sim):

    t_original = np.linspace(
        0,
        len(t_sim),
        len(signal)
    )

    interpolator = interp1d(
        t_original,
        signal,
        kind="linear",
        fill_value="extrapolate"
    )

    return interpolator(
        np.arange(len(t_sim))
    )


def smooth_signal(signal, sigma=10):

    return gaussian_filter1d(
        signal,
        sigma=sigma
    )


def generate_demand_profile(t_sim):

    rng = np.random.default_rng(seed=42)

    t_day = t_sim % sim_config.secs_per_day

    demand = (
        1500
        + 2500 * np.exp(
            -((t_day - 68400) ** 2)
            / (2 * 5400**2)
        )
    )

    noise = 100 * rng.standard_normal(len(t_sim))

    demand += noise

    return np.clip(
        demand,
        500,
        5000
    )


def generate_tariff_profile(t_sim):

    tariff = np.ones(len(t_sim)) * 0.5

    t_day = (
        t_sim % sim_config.secs_per_day
    ) / 3600

    peak = (
        (t_day >= 18)
        & (t_day <= 21)
    )

    tariff[peak] = 1.2

    return tariff