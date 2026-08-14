import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import mean_squared_error, mean_absolute_error

def test_and_plot_gfs_vs_real():
    lat = -27.5967
    lon = -48.5492
    
    # start_date = '2025-07-15'
    # end_date = '2025-07-21'

    start_date = '2025-01-01'
    end_date = '2025-01-07'

    model_to_test = "gfs_seamless"
    
    url_forecast = "https://historical-forecast-api.open-meteo.com/v1/forecast"
    url_real = "https://archive-api.open-meteo.com/v1/archive"
    
    print(f"=== COMPARANDO GFS_SEAMLESS VS REAL (ERA5) ===")
    print(f"Período: {start_date} a {end_date}\n")

    base_params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": "global_tilted_irradiance",
        "timezone": "America/Sao_Paulo",
        "tilt": 25,
        "azimuth": 180
    }

    try:
        # 1. Buscando dados da PREVISÃO (GFS_SEAMLESS)
        print("Buscando dados de previsão (gfs_seamless)...")
        params_forecast = base_params.copy()
        params_forecast["models"] = model_to_test
        
        res_fcst = requests.get(url_forecast, params=params_forecast, timeout=15)
        res_fcst.raise_for_status()
        data_fcst = res_fcst.json()
        
        tilt_key_fcst = f"global_tilted_irradiance_{model_to_test}"
        if tilt_key_fcst not in data_fcst["hourly"]:
            tilt_key_fcst = "global_tilted_irradiance"
            
        irr_forecast = [float(v) if v is not None else 0.0 for v in data_fcst["hourly"][tilt_key_fcst]]

        # 2. Buscando dados REAIS (ERA5 Archive)
        print("Buscando dados reais (ERA5)...")
        res_real = requests.get(url_real, params=base_params, timeout=15)
        res_real.raise_for_status()
        data_real = res_real.json()
        
        irr_real = [float(v) if v is not None else 0.0 for v in data_real["hourly"]["global_tilted_irradiance"]]

        # 3. Cálculo de Métricas (Impresso apenas no terminal)
        y_true = np.array(irr_real)
        y_pred = np.array(irr_forecast)
        
        if len(y_true) == len(y_pred):
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            print("\n--- MÉTRICAS DE DESEMPENHO ---")
            print(f"RMSE: {rmse:.2f} W/m²")
            print(f"MAE:  {mae:.2f} W/m²\n")
        else:
            print("[ERRO] Tamanho dos vetores não coincide. Não foi possível calcular métricas.")
            return

        # 4. Ajuste do Eixo X (Dias de 1 a 7)
        # O vetor começa no dia 1 e avança em frações de hora (1 hora = 1/24 do dia)
        dias_x = 1 + np.arange(len(y_true)) / 24.0

        # 5. Plotagem
        plt.figure(figsize=(14, 7))
        
        # Linha do Clima Real (Preta e Contínua)
        plt.plot(dias_x, y_true, label="Real", 
                 color="black", linestyle="-", linewidth=2, zorder=10)
                 
        # Linha da Previsão (Vermelha e Tracejada)
        plt.plot(dias_x, y_pred, label="Previsão", 
                 color="red", linestyle="--", linewidth=2, zorder=5)

        # Configurações do gráfico
        plt.title("Cenário 2: verão", fontsize=14, fontweight='bold')
        plt.ylabel("Irradiância Global (W/m²)", fontsize=15)
        plt.xlabel("Dias", fontsize=15)
        plt.tick_params(axis='both', labelsize=14)
        # Trava as marcações do eixo X exatamente nos números inteiros de 1 a 7
        plt.xticks(range(1, 8))
        # O limite vai até 8 para mostrar as 24h completas do 7º dia
        plt.xlim([1, 8]) 
        # plt.ylim(0, 1000)
        
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.legend(loc='upper right', fontsize=15)
        plt.tight_layout()
        plt.show()
        
    except requests.exceptions.RequestException as e:
        print(f"[FALHA DE REDE/API]: {e}")
    except Exception as e:
        print(f"[ERRO NO CÓDIGO]: {e}")

if __name__ == "__main__":
    test_and_plot_gfs_vs_real()