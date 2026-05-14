import matplotlib.pyplot as plt

def plot_comparison(results_dict, t, demand, generation_real):
    """
    Compara múltiplos controladores em um único conjunto de subplots.
    results_dict: {'Nome': results_obj}
    """
    # Usa o tempo do primeiro resultado para o eixo X
    first_res = list(results_dict.values())[0]
    t_hours = t[:len(first_res["soc"])] / 3600
    n = len(first_res["soc"])

    plt.figure(figsize=(12, 16))
    
    # Cores e estilos para distinguir
    styles = {'ORÁCULO': ('black', '-'), 'API FORECAST': ('blue', '--'), 'CEGO': ('red', ':')}

    # 1. SOC
    plt.subplot(5, 1, 1)
    for name, res in results_dict.items():
        color, ls = styles.get(name, (None, '-'))
        plt.plot(t_hours, res["soc"] * 100, label=name, color=color, linestyle=ls)
    plt.axhline(y=80, color='gray', linestyle='-.', alpha=0.5, label="Ref")
    plt.ylabel("SOC (%)")
    plt.legend(loc='upper right')
    plt.grid(True, alpha=0.3)

    # 2. LOH
    plt.subplot(5, 1, 2)
    for name, res in results_dict.items():
        color, ls = styles.get(name, (None, '-'))
        plt.plot(t_hours, res["loh"] * 100, color=color, linestyle=ls)
    plt.axhline(y=50, color='gray', linestyle='-.', alpha=0.5)
    plt.ylabel("LOH (%)")
    plt.grid(True, alpha=0.3)

    # 3. Potência da Bateria (P_bat)
    plt.subplot(5, 1, 3)
    for name, res in results_dict.items():
        color, ls = styles.get(name, (None, '-'))
        plt.plot(t_hours, res["p_bat"], color=color, linestyle=ls)
    plt.ylabel("P_bat (W)")
    plt.grid(True, alpha=0.3)

    # 4. Potência da Rede (P_grid)
    plt.subplot(5, 1, 4)
    for name, res in results_dict.items():
        color, ls = styles.get(name, (None, '-'))
        plt.plot(t_hours, res["p_grid"], color=color, linestyle=ls)
    plt.ylabel("P_grid (W)")
    plt.grid(True, alpha=0.3)

    # 5. Balanço Energético (Real)
    plt.subplot(5, 1, 5)
    plt.plot(t_hours, generation_real[:n], label="Geração Real", color='green', alpha=0.6)
    plt.plot(t_hours, demand[:n], label="Demanda", color='orange', alpha=0.6)
    plt.fill_between(t_hours, generation_real[:n], demand[:n], color='gray', alpha=0.1)
    plt.ylabel("Potência (W)")
    plt.xlabel("Tempo (h)")
    plt.legend(loc='upper right')
    plt.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()