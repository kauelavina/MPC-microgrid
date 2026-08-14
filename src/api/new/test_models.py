import requests
import pandas as pd
import matplotlib.pyplot as plt

def test_and_plot_solar_models():
    lat = -27.5967
    lon = -48.5492
    
    # start_date = "2024-04-09"
    # end_date = "2024-04-13"
    #start_date = "2025-05-22"
    #end_date = '2025-05-28'

    # start_date = '2026-04-25' # esse é da seção de previsão
    # end_date = '2026-05-01'

    #start_date = '2025-02-01' # esse é do verão
    #end_date = '2025-02-07'

    start_date = '2025-07-15'
    end_date = '2025-07-21'

    # 1. Definindo múltiplos modelos para comparação
    # best_match servirá como nossa "linha de base" (dado consolidado)
    models_to_test = ["best_match", "ecmwf_ifs04", "gfs_seamless", "icon_seamless"]
    models_str = ",".join(models_to_test)
    
    url = "https://historical-forecast-api.open-meteo.com/v1/forecast"
    
    print(f"=== TESTANDO E PLOTANDO MODELOS (HISTORICAL FORECAST) ===")
    print(f"Período: {start_date} a {end_date}")
    print(f"Modelos requisitados: {models_str}\n")

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": "global_tilted_irradiance",
        "timezone": "America/Sao_Paulo",
        "tilt": 25,
        "azimuth": 180,
        "models": models_str
    }
    
    try:
        # Faz a requisição
        res = requests.get(url, params=params, timeout=15)
        if res.status_code != 200:
            print(f"[ERRO API] Status {res.status_code}: {res.text[:100]}")
            return
            
        data = res.json()
        hourly = data.get("hourly", {})
        
        # O eixo X (tempo) é o mesmo para todos os modelos
        time_data = pd.to_datetime(hourly.get("time", []))
        
        if len(time_data) == 0:
            print("[ERRO] Nenhum dado de tempo retornado.")
            return

        plt.figure(figsize=(14, 7))
        
        # 2. Iterando sobre cada modelo requisitado para buscar a chave dinâmica correta
        for model in models_to_test:
            # A Open-Meteo sufixa o nome do modelo na variável quando múltiplos são chamados
            tilt_key = f"global_tilted_irradiance_{model}"
            
            if tilt_key in hourly and hourly[tilt_key]:
                irradiance_data = hourly[tilt_key]
                clean_irradiance = [float(v) if v is not None else 0.0 for v in irradiance_data]
                
                # Destaca o 'best_match' (nosso dado de referência) com uma linha mais grossa e cor preta
                if model == "best_match":
                    plt.plot(time_data, clean_irradiance, label="BEST MATCH (Referência)", 
                             color="black", linewidth=3, zorder=5)
                else:
                    plt.plot(time_data, clean_irradiance, label=f"Previsão: {model.upper()}", 
                             linewidth=2, alpha=0.8, marker='.', markersize=4)
            else:
                print(f"[AVISO] Dados não encontrados para o modelo: {model}")

        url_real = "https://archive-api.open-meteo.com/v1/archive"

        params_real = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date,
            "end_date": end_date,
            "hourly": "global_tilted_irradiance", # A variável tem o mesmo nome
            "timezone": "America/Sao_Paulo",
            "tilt": 25,
            "azimuth": 180
        }

        # Fazendo a chamada para pegar a realidade
        res_real = requests.get(url_real, params=params_real)
        data_real = res_real.json()

        irradiancia_real = data_real["hourly"]["global_tilted_irradiance"]

        # Limpando os dados reais (removendo Nones)
        clean_real = [float(v) if v is not None else 0.0 for v in irradiancia_real]

        plt.plot(time_data, clean_real, label="DADO REAL OCORRIDO (ERA5)", 
         color="red", linewidth=1, linestyle='-', zorder=10)
        
        # --- PLOTAGEM ---
        plt.title("Comparação Histórica: Previsões de Radiação vs. Best Match", fontsize=14, fontweight='bold')
        plt.ylabel("Irradiância Global Inclinada (W/m²)", fontsize=12)
        plt.xlabel("Tempo", fontsize=12)
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.legend(loc='upper right', fontsize=11)
        plt.tight_layout()
        plt.show()
        
    except requests.exceptions.RequestException as e:
        print(f"[FALHA DE REDE]: {e}")
    except Exception as e:
        print(f"[ERRO NO CÓDIGO]: {e}")

if __name__ == "__main__":
    test_and_plot_solar_models()