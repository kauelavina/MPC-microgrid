import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def test_and_plot_irradiance_and_power():
    lat = -27.5967
    lon = -48.5492
    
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
        # Nota: A Archive API suporta global_tilted_irradiance desde que tilt e azimuth sejam passados.
        print("Buscando dados reais (ERA5)...")
        res_real = requests.get(url_real, params=base_params, timeout=15)
        res_real.raise_for_status()
        data_real = res_real.json()
        
        irr_real = [float(v) if v is not None else 0.0 for v in data_real["hourly"]["global_tilted_irradiance"]]

        # 3. Alinhamento de Matrizes
        y_true_irr = np.array(irr_real)
        y_pred_irr = np.array(irr_forecast)
        
        min_len = min(len(y_true_irr), len(y_pred_irr))
        y_true_irr = y_true_irr[:min_len]
        y_pred_irr = y_pred_irr[:min_len]

        # 4. CONVERSÃO PARA POTÊNCIA (W)
        # Utilizando os dados da RealSolarConfig: 
        # Area = 54.24, Eff = 0.217, PR = 0.80
        fator_conversao = 54.24 * 0.217 * 0.80
        
        y_true_power = y_true_irr * fator_conversao
        y_pred_power = y_pred_irr * fator_conversao

        # Eixo X (Dias de 1 a 7)
        dias_x = 1 + np.arange(min_len) / 24.0

        # 5. Plotagem com 2 Subplots
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)
        
        # --- SUBPLOT 1: IRRADIÂNCIA ---
        ax1.plot(dias_x, y_true_irr, label="Real", color="black", linestyle="-", linewidth=2, zorder=10)
        ax1.plot(dias_x, y_pred_irr, label="Previsão", color="red", linestyle="--", linewidth=2, zorder=5)
        
        ax1.set_title("Cenário 2: Verão - Irradiância Solar vs Potência Injetada", fontsize=15, fontweight='bold')
        ax1.set_ylabel("Irradiância (W/m²)", fontsize=14)
        ax1.grid(True, linestyle='--', alpha=0.6)
        ax1.legend(loc='upper right', fontsize=14)
        ax1.tick_params(axis='y', labelsize=13)

        # --- SUBPLOT 2: POTÊNCIA (W) ---
        ax2.plot(dias_x, y_true_power, label="Real", color="black", linestyle="-", linewidth=2, zorder=10)
        ax2.plot(dias_x, y_pred_power, label="Previsão", color="red", linestyle="--", linewidth=2, zorder=5)
        
        ax2.set_ylabel("Potência Calculada (W)", fontsize=14)
        ax2.set_xlabel("Dias", fontsize=15)
        ax2.grid(True, linestyle='--', alpha=0.6)
        ax2.tick_params(axis='both', labelsize=13)
        
        # Configurações do Eixo X (compartilhado)
        plt.xticks(range(1, 8))
        plt.xlim([1, 8]) 
        
        plt.tight_layout()
        plt.show()
        
    except requests.exceptions.RequestException as e:
        print(f"[FALHA DE REDE/API]: {e}")
    except Exception as e:
        print(f"[ERRO NO CÓDIGO]: {e}")

if __name__ == "__main__":
    test_and_plot_irradiance_and_power()