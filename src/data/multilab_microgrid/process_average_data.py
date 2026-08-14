import os
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def generate_weekly_separated_profiles(csv_path, n_days=30):
    """Lê o CSV do inversor, soma a contribuição dos inversores concorrentes,

    separa os perfis em dias úteis vs. fins de semana (para carga e solar)
    e reconstrói o horizonte mensal intercalando-os cronologicamente.
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Arquivo {csv_path} não encontrado.")

    print("Lendo banco de dados unificado dos inversores...")
    df = pd.read_csv(csv_path)
    df["time"] = pd.to_datetime(df["time"])

    # 1. TRATAMENTO CONCORRENTE: Agrupa por minuto e soma os dois inversores
    print("Agrupando e somando inversores concorrentes por minuto...")
    df_min = (
        df.groupby(df["time"].dt.floor("1Min"))[
            ["total_load_power", "pv_power"]
        ]
        .sum()
        .interpolate(method="linear")
    )

    # 2. EXTRAÇÃO DE CARACTERÍSTICAS TEMPORAIS
    df_min["minute_of_day"] = df_min.index.hour * 60 + df_min.index.minute
    # .dayofweek retorna: 0=Segunda, 4=Sexta, 5=Sábado, 6=Domingo
    df_min["is_weekend"] = df_min.index.dayofweek.isin([5, 6])

    # 3. CÁLCULO DOS PERFIS DIÁRIOS MÉDIOS SEPARADOS
    print("Separando perfis de Dias Úteis dos Finais de Semana...")
    profiles = df_min.groupby(["is_weekend", "minute_of_day"]).mean()

    # Extração das matrizes base (1440 minutos cada)
    weekday_demand = profiles.loc[False, "total_load_power"].values
    weekend_demand = profiles.loc[True, "total_load_power"].values

    weekday_solar = profiles.loc[False, "pv_power"].values
    weekend_solar = profiles.loc[True, "pv_power"].values

    # 4. MONTAGEM CRONOLÓGICA DO PERFIL MENSAL (Intercalando 5x2)
    print(f"Montando série temporal de {n_days} dias...")
    demand_monthly = []
    solar_monthly = []

    # Alinha o início da simulação com o dia da semana real do primeiro dado do CSV
    start_dayofweek = df_min.index.min().dayofweek

    for day in range(n_days):
        current_dayofweek = (start_dayofweek + day) % 7
        is_weekend = current_dayofweek in [5, 6]

        if is_weekend:
            demand_monthly.extend(weekend_demand)
            solar_monthly.extend(weekend_solar)
        else:
            demand_monthly.extend(weekday_demand)
            solar_monthly.extend(weekday_solar)

    return {
        "weekday_demand": weekday_demand,
        "weekend_demand": weekend_demand,
        "weekday_solar": weekday_solar,
        "weekend_solar": weekend_solar,
        "demand_monthly": np.array(demand_monthly),
        "solar_monthly": np.array(solar_monthly),
    }


# VALIDAÇÃO VISUAL DO COMPORTAMENTO ÚTIL VS. FIM DE SEMANA
if __name__ == "__main__":
    current_dir = Path(__file__).resolve().parent
    project_root = current_dir.parent.parent
    csv_file_path = (
        project_root
        # / "src"
        / "data"
        / "multilab_microgrid"
        / "inverter_state_export.csv"
    )

    # Executa a separação
    data_dict = generate_weekly_separated_profiles(
        str(csv_file_path), n_days=30
    )

    # Plotagem comparativa das curvas base de 24h
    horas_dia = np.arange(1440) / 60
    plt.figure(figsize=(14, 10))

    # Subplot 1: Consumo Elétrico (Demanda)
    plt.subplot(2, 1, 1)
    plt.plot(
        horas_dia,
        data_dict["weekday_demand"],
        label="Dia Útil (Seg-Sex)",
        color="darkblue",
        linewidth=2,
    )
    plt.plot(
        horas_dia,
        data_dict["weekend_demand"],
        label="Fim de Semana (Sáb-Dom)",
        color="crimson",
        linestyle="--",
        linewidth=2,
    )
    plt.title("Comparativo de Demanda: Dia Útil vs Fim de Semana")
    plt.ylabel("Potência Requerida pelas Cargas (W)")
    plt.xlim(0, 24)
    plt.legend()
    plt.grid(True, alpha=0.3)

    # Subplot 2: Geração Solar Fotovoltaica
    plt.subplot(2, 1, 2)
    plt.plot(
        horas_dia,
        data_dict["weekday_solar"],
        label="Solar: Dia Útil",
        color="gold",
        linewidth=2,
    )
    plt.plot(
        horas_dia,
        data_dict["weekend_solar"],
        label="Solar: Fim de Semana",
        color="orange",
        linestyle="--",
        linewidth=2,
    )
    plt.title("Comparativo de Geração Solar: Dia Útil vs Fim de Semana")
    plt.xlabel("Hora do Dia (h)")
    plt.ylabel("Potência Gerada pelos Painéis (W)")
    plt.xlim(0, 24)
    plt.legend()
    plt.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()