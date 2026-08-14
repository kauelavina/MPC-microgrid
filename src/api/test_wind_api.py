import matplotlib.pyplot as plt
import pandas as pd
import requests

# Função API
def get_small_wind_forecast(lat=-27.5967, lon=-48.5492, days=7):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "wind_speed_10m",
        "wind_speed_unit": "ms",
        "forecast_days": days,
        "timezone": "America/Sao_Paulo"
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        return pd.DataFrame({
            "time": pd.to_datetime(data["hourly"]["time"]),
            "v_wind": data["hourly"]["wind_speed_10m"]
        })
    except Exception as e:
        print(f"Erro na API: {e}")
        return None

def main():
    print("Buscando dados de vento para Florianópolis...")
    df = get_small_wind_forecast()

    if df is not None:
        plt.figure(figsize=(12, 6))
        
        # Plot da velocidade do vento
        plt.plot(df["time"], df["v_wind"], label="Velocidade do Vento (10m)", color="dodgerblue", linewidth=2)
        
        # Linha de referência de cut-in (inércia da turbina)
        plt.axhline(y=2.5, color="red", linestyle="--", alpha=0.7, label="Cut-in Típico (2.5 m/s)")
        
        # Gráfico
        plt.title("Previsão de vento para a próxima semana - Florianópolis", fontsize=14)
        plt.xlabel("Data e Hora", fontsize=12)
        plt.ylabel("Velocidade (m/s)", fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.legend()
        
        # Rotacionar datas para melhor leitura
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        print("Plotando gráfico...")
        plt.show()
    else:
        print("Não foi possível gerar o gráfico devido a erro nos dados.")

if __name__ == "__main__":
    main()