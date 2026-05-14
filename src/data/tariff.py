import numpy as np

def generate_tariff(t_sim, secs_per_day):

    hour = (t_sim % secs_per_day) / 360.0

    tariff = np.full(len(t_sim), 0.50)

    tariff[(hour >= 7) & (hour < 18)] = 1.0
    tariff[(hour >= 18) & (hour < 21)] = 2.5

    return tariff