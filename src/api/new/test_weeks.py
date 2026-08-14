import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import mean_squared_error, mean_absolute_error
from datetime import datetime, timedelta

def test_and_plot_summer_weeks():
    lat = -27.5967
    lon = -48.5492
    model_to_test = "gfs_seamless"
    
    url_forecast = "https://historical-forecast-api.open-meteo.com/v1/forecast"
    url_real = "https://archive-api.open-meteo.com/v1/archive"
    
    # As 4 semanas do seu script MATLAB
    semanas_inicio = ['2026-01-01', '2026-01-15', '2026-02-01', '2026-02-15']
    titulos = ['Início de Janeiro', 'Meio de Janeiro', 'Início de Fevereiro', 'Meio de Fevereiro']

    print("=== ANÁLISE DE ERRO: VARIABILIDADE NO VERÃO (GFS vs REAL) ===")
    
    # Cria a figura com 4 subplots (4 linhas, 1 coluna)
    fig, axes = plt.subplots(4, 1, figsize=(14, 16), sharex=False)
    
    for i, start_str in enumerate(semanas_inicio):
        # Calcula o fim da semana (7 dias no total)
        start_dt = datetime.strptime(start_str, "%Y-%m-%d")
        end_dt = start_dt + timedelta(days=6)
        end_str = end_dt.strftime("%Y-%m-%d")
        
        print(f"\n[{titulos[i]}] Processando período: {start_str} a {end_str}...")

        base_params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_str,
            "end_date": end_str,
            "hourly": "global_tilted_irradiance",
            "timezone": "America/Sao_Paulo",
            "tilt": 25,
            "azimuth": 180
        }

        try:
            # 1. PREVISÃO (GFS_SEAMLESS)
            params_forecast = base_params.copy()
            params_forecast["models"] = model_to_test
            res_fcst = requests.get(url_forecast, params=params_forecast, timeout=15)
            res_fcst.raise_for_status()
            data_fcst = res_fcst.json()
            
            tilt_key_fcst = f"global_tilted_irradiance_{model_to_test}"
            if tilt_key_fcst not in data_fcst["hourly"]:
                tilt_key_fcst = "global_tilted_irradiance"
                
            irr_forecast = [float(v) if v is not None else 0.0 for v in data_fcst["hourly"][tilt_key_fcst]]

            # 2. REAIS (ERA5 Archive)
            res_real = requests.get(url_real, params=base_params, timeout=15)
            res_real.raise_for_status()
            data_real = res_real.json()
            
            irr_real = [float(v) if v is not None else 0.0 for v in data_real["hourly"]["global_tilted_irradiance"]]

            # 3. Métricas
            y_true = np.array(irr_real)
            y_pred = np.array(irr_forecast)
            
            # Garante que os tamanhos batem antes de calcular
            min_len = min(len(y_true), len(y_pred))
            y_true = y_true[:min_len]
            y_pred = y_pred[:min_len]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            print(f"RMSE: {rmse:.2f} W/m² | MAE: {mae:.2f} W/m²")

            # 4. Plotagem no Subplot atual (axes[i])
            dias_x = 1 + np.arange(len(y_true)) / 24.0
            
            axes[i].plot(dias_x, y_true, label="Real", color="black", linestyle="-", linewidth=2, zorder=10)
            axes[i].plot(dias_x, y_pred, label="Previsão", color="red", linestyle="--", linewidth=2, zorder=5)

            # Estética de cada subplot
            axes[i].set_title(f"{titulos[i]} ({start_str}) | RMSE: {rmse:.2f} W/m²", fontsize=14, fontweight='bold')
            axes[i].set_ylabel("Radiação (W/m²)", fontsize=13)
            axes[i].tick_params(axis='both', labelsize=12)
            axes[i].set_xticks(range(1, 8))
            axes[i].set_xlim([1, 8])
            axes[i].grid(True, linestyle='--', alpha=0.6)
            
            # Adiciona a legenda apenas no primeiro gráfico para não poluir
            if i == 0:
                axes[i].legend(loc='upper right', fontsize=13)
                
            # Eixo X com nome apenas no último gráfico
            if i == 3:
                axes[i].set_xlabel("Dias", fontsize=14)
            else:
                axes[i].set_xticklabels([]) # Esconde os números do eixo X nos gráficos de cima

        except Exception as e:
            print(f"[ERRO na {titulos[i]}]: {e}")

    # Ajusta o espaçamento entre os gráficos
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    test_and_plot_summer_weeks()