import numpy as np

def generate_demand_profile(t_sim, secs_per_day):
    rng = np.random.default_rng(seed=42)

    t_day = t_sim % secs_per_day

    demand = 1500 + 2500 * np.exp(
        -((t_day - 6840) ** 2) / (2 * 540**2)
    )

    noise = 100 * rng.standard_normal(len(t_sim))

    demand += noise

    return np.clip(demand, 500, 5000)