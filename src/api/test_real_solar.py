import sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# Encontra a raiz do projeto
project_root = Path(__file__).resolve().parents[2]
sys.path.append(str(project_root))

from src.api.weather_api import get_solar_actual, get_solar_forecast

def validate_solar_generation():
    # Ajuste temporal (Inversor está em 2026, Servidor da API precisa de 2024)
    start_date_csv = "2026-04-09"
    start_date_api = "2024-04-09"
    dias_simulacao = 4

    print("Baixando dados reais da API (ERA5)...")
    api_real_power = get_solar_actual(start_date=start_date_api, days=dias_simulacao)
    
    print("Baixando dados de previsão da API...")
    api_forecast_power = get_solar_forecast(start_date=start_date_api, days=dias_simulacao)
    
    # Validação
    tamanho_menor = min(len(api_real_power), len(api_forecast_power))
    if tamanho_menor == 0:
        print("\nErro: Alguma das APIs retornou vazio. Abortando plotagem.")
        return
        
    # Iguala as listas para o menor tamanho
    api_real_power = api_real_power[:tamanho_menor]
    api_forecast_power = api_forecast_power[:tamanho_menor]
    
    # Cria eixo de tempo horário de 2026
    t_api = pd.date_range(
        start=f"{start_date_csv} 00:00", 
        periods=tamanho_menor, 
        freq="h", 
        tz="America/Sao_Paulo"
    )

    # dados físicos do CSV
    print("Processando dados físicos do Inversor (CSV)...")
    current_dir = Path(__file__).resolve().parent
    csv_path = current_dir.parent.parent / "src" / "data" / "multilab_microgrid" / "inverter_state_export.csv"
    
    df = pd.read_csv(csv_path)
    df["time"] = pd.to_datetime(df["time"]).dt.tz_convert("America/Sao_Paulo")
    df_abril = df[df["time"] >= "2026-04-09 00:00:00-03:00"].copy()
    
    # Tratamento Físico de Potência (Watts) em Sensores de Alta Frequência
    df_abril["time_min"] = df_abril["time"].dt.floor("1Min")
    df_inv_min = df_abril.groupby(["time_min", "asset_id"])["pv_power"].mean().reset_index()
    df_total_min = df_inv_min.groupby("time_min")["pv_power"].sum().reset_index()
    df_total_min["time_hour"] = df_total_min["time_min"].dt.floor("h")
    df_hourly_csv = df_total_min.groupby("time_hour")["pv_power"].mean()

    # plot
    plt.figure(figsize=(15, 7))
    
    # 1: medição física do laboratório
    plt.plot(df_hourly_csv.index, df_hourly_csv.values, label="Medição Real Inversores (Média Horária)", 
             color="orange", alpha=0.9, linewidth=2)
             
    # 2: clima real que ocorreu
    plt.plot(t_api, api_real_power, label="Clima Real Estimado (API Atual x Modelagem 11.77 kWp)", 
             color="blue", alpha=0.7, linewidth=2)

    # 3: previsão do tempo
    plt.plot(t_api, api_forecast_power, label="Previsão Meteorológica (Historical Forecast API)", 
             color="green", linestyle="--", linewidth=2)
    
    # detalhes visuais
    plt.title("Previsão vs. estimativa vs. geração real")
    plt.ylabel("Potência Gerada (W)")
    plt.xlabel("Tempo")
    plt.grid(True, alpha=0.3)
    plt.legend(loc="upper right")
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    validate_solar_generation()