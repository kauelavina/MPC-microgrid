import requests
import pandas as pd
import matplotlib.pyplot as plt

def test_and_plot_solar_models():
    lat = -27.5967
    lon = -48.5492
    
    # Recuo temporal para o servidor real da API encontrar os dados
    start_date = "2024-04-09"
    end_date = "2024-04-13"
    
    # Vamos focar apenas no best_match para gerar o gráfico
    model = "best_match"
    
    url = "https://historical-forecast-api.open-meteo.com/v1/forecast"
    
    print(f"=== TESTANDO E PLOTANDO MODELO (HISTORICAL FORECAST) ===")
    print(f"Período de Teste: {start_date} a {end_date}")
    print(f"Modelo: {model.upper()}\n")

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": "global_tilted_irradiance", # Focando apenas na radiação na placa
        "timezone": "America/Sao_Paulo",
        "tilt": 25,
        "azimuth": 180,
        "models": model
    }
    
    try:
        # Faz a requisição
        res = requests.get(url, params=params, timeout=15)
        if res.status_code != 200:
            print(f"[ERRO API] Status {res.status_code}: {res.text[:50]}")
            return
            
        data = res.json()
        hourly = data.get("hourly", {})
        
        tilt_key = "global_tilted_irradiance"
        
        # Verifica se os dados vieram
        if tilt_key not in hourly or not hourly[tilt_key]:
            print(f"[ERRO] A chave '{tilt_key}' não retornou dados ou não existe.")
            print(f"Chaves recebidas: {list(hourly.keys())}")
            return
            
        irradiance_data = hourly[tilt_key]
        time_data = hourly["time"]
        
        # Converte os zeros (ou Nones) para facilitar a visualização e checagem
        clean_irradiance = [float(v) if v is not None else 0.0 for v in irradiance_data]
        
        print(f"Dados extraídos com sucesso: {len(clean_irradiance)} pontos horarios.")
        print(f"Pico de Radiação Encontrado: {max(clean_irradiance)} W/m²")
        
        # --- PLOTAGEM ---
        
        # Cria um Pandas Series para plotar facilmente com datas no eixo X
        df_plot = pd.DataFrame({
            "time": pd.to_datetime(time_data),
            "irradiance": clean_irradiance
        })
        df_plot.set_index("time", inplace=True)
        
        plt.figure(figsize=(12, 6))
        plt.plot(df_plot.index, df_plot["irradiance"], 
                 label=f"Previsão de Radiação Inclinada ({model})", 
                 color="green", linewidth=2, marker='o', markersize=3)
        
        plt.title(f"Teste de Plotagem Direta da API - Modelo: {model.upper()}")
        plt.ylabel("Irradiância (W/m²)")
        plt.xlabel("Tempo")
        plt.grid(True, alpha=0.4)
        plt.legend()
        plt.tight_layout()
        plt.show()
        
    except Exception as e:
        print(f"[FALHA DE REDE OU CÓDIGO]: {e}")

if __name__ == "__main__":
    test_and_plot_solar_models()