import matplotlib.pyplot as plt


def plot_results(results, t, demand, generation):

    t_hours = t[:len(results["soc"])] / 3600
    plt.figure(figsize=(14, 14))

    # SOC

    plt.subplot(6, 1, 1)
    plt.plot(t_hours, results["soc"] * 100)
    plt.ylabel("SOC (%)")
    plt.grid(True)

    # LOH

    plt.subplot(6, 1, 2)
    plt.plot(t_hours, results["loh"] * 100)
    plt.ylabel("LOH (%)")
    plt.grid(True)

    # Geração x Demanda

    plt.subplot(6, 1, 3)
    n = len(results["soc"])
    plt.plot(t_hours, generation[:n], label="Geração")
    plt.plot(t_hours,demand[:n],label="Demanda")
    plt.ylabel("Potência (W)")
    plt.legend()
    plt.grid(True)

    # Bateria

    plt.subplot(6, 1, 4)
    plt.plot(t_hours, results["p_bat"])
    plt.ylabel("P_bat (W)")
    plt.grid(True)

    # Hidrogênio

    plt.subplot(6, 1, 5)
    plt.plot(t_hours, results["p_el"], label="Eletrólise")
    plt.plot(t_hours, results["p_fc"], label="Fuel Cell")
    plt.ylabel("Potência (W)")
    plt.legend()
    plt.grid(True)

    # Rede

    plt.subplot(6, 1, 6)
    plt.plot( t_hours, results["p_grid"])
    plt.ylabel("P_grid (W)")
    plt.xlabel("Tempo (h)")
    plt.grid(True)
    plt.tight_layout()
    plt.show()