from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import os

def plot_real_microgrid_dynamics(csv_path):
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Arquivo {csv_path} não encontrado.")

    print("Carregando dados brutos do inversor...")
    df = pd.read_csv(csv_path)
    df["time"] = pd.to_datetime(df["time"])

    # 1. ISOLAMENTO DO MAIOR BLOCO CONTÍNUO (Bloco de Abril)
    print("Isolando o bloco contínuo de telemetria real (Abril)...")
    df_block = df[df["time"] >= "2026-04-09"].copy()

    # Arredonda o tempo para o minuto mais próximo
    df_block["time_min"] = df_block["time"].dt.floor("1Min")

    # 2. CONSOLIDACÃO DOS INVERSORES CO-CENTRAIS
    print("Sincronizando e consolidando inversores concorrentes...")
    df_timeline = (
        df_block.groupby("time_min")
        .agg(
            {
                # CORREÇÃO: Utilizar a média das amostras no mesmo minuto
                "total_load_power": "mean",  
                "pv_power": "mean",  
                "battery_soc": "mean", 
            }
        )
        .sort_index()
    )

    # Convertendo o índice de tempo para horas de simulação contínua decorridas
    tempo_horas = (
        (df_timeline.index - df_timeline.index.min()).total_seconds() / 3600
    )

    # Cálculo do balanço líquido de potência instantâneo (P_net)
    p_net = df_timeline["pv_power"] - df_timeline["total_load_power"]

    # 3. CONFIGURAÇÃO DOS PLOTS SINCRONIZADOS
    print("Gerando gráficos de dinâmica real...")
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 10), sharex=True)

    # Subplot 1: Geração Solar vs. Demanda Real
    ax1.plot(
        tempo_horas,
        df_timeline["pv_power"],
        label="Geração Solar Real (PV)",
        color="gold",
        alpha=0.9,
    )
    ax1.plot(
        tempo_horas,
        df_timeline["total_load_power"],
        label="Demanda Real (Load)",
        color="darkblue",
        alpha=0.8,
    )
    ax1.set_ylabel("Potência (Watts)")
    ax1.set_title(
        "Análise Temporal de Dinâmica Real: Janela de Telemetria de Abril"
    )
    ax1.legend(loc="upper right")
    ax1.grid(True, alpha=0.2)

    # Subplot 2: Balanço Líquido Instantâneo (P_net)
    ax2.fill_between(
        tempo_horas,
        p_net,
        0,
        where=(p_net >= 0),
        color="green",
        alpha=0.3,
        label="Excedente (Carga/H2)",
    )
    ax2.fill_between(
        tempo_horas,
        p_net,
        0,
        where=(p_net < 0),
        color="red",
        alpha=0.3,
        label="Déficit (Descarga/Rede)",
    )
    ax2.axhline(y=0, color="black", linestyle="-", alpha=0.5)
    ax2.set_ylabel("P_net Instantâneo (W)")
    ax2.legend(loc="upper right")
    ax2.grid(True, alpha=0.2)

    # Subplot 3: SOC Real da Bateria
    ax3.plot(
        tempo_horas,
        df_timeline["battery_soc"],
        label="SOC Real da Bateria",
        color="teal",
        linewidth=2,
    )
    ax3.set_ylabel("SOC (%)")
    ax3.set_xlabel("Tempo Decorrido na Janela Real (Horas)")
    ax3.set_ylim(0, 100)
    ax3.legend(loc="upper right")
    ax3.grid(True, alpha=0.2)

    plt.tight_layout()
    plt.show()

    return df_timeline

if __name__ == "__main__":
    current_dir = Path(__file__).resolve().parent
    project_root = current_dir.parent.parent.parent
    csv_file = (
        project_root
        / "src"
        / "data"
        / "multilab_microgrid"
        / "inverter_state_export.csv"
    )

    data_processada = plot_real_microgrid_dynamics(str(csv_file))