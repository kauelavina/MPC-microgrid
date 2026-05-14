import numpy as np

from scipy.ndimage import gaussian_filter1d

from src.config.settings import SimulationConfig


sim_config = SimulationConfig()


def generate_base_demand(t_sim):
    seconds_in_day = sim_config.secs_per_day
    hour_vector = (
        (t_sim % seconds_in_day)
        / 3600
    )

    demand = np.full(
        len(t_sim),
        500.0
    )

    day_mask = (
        (hour_vector >= 8)
        & (hour_vector <= 18)
    )

    demand[day_mask] = 2000.0

    return demand


def smooth_demand(
    demand,
    sigma=5
):

    return gaussian_filter1d(
        demand,
        sigma=sigma
    )


def generate_noise(
    n_points,
    noise_std=40
):

    noise_raw = np.random.normal(
        loc=0,
        scale=noise_std,
        size=n_points
    )

    noise_smooth = gaussian_filter1d(
        noise_raw,
        sigma=8
    )

    return noise_smooth


def generate_demand_profile(t_sim):

    demand_base = generate_base_demand(
        t_sim
    )

    demand_smooth = smooth_demand(
        demand_base
    )

    noise = generate_noise(
        len(t_sim)
    )

    demand_final = demand_smooth + noise

    demand_final = np.maximum(
        demand_final,
        300
    )

    return demand_final