import requests
import pandas as pd
import numpy as np

def get_small_wind_forecast(lat=-27.5967, lon=-48.5492, days=7):
    url = "https://api.open-meteo.com/v1/forecast"
    
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "wind_speed_10m", # Altura real para turbinas pequenas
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