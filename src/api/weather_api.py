import requests
from datetime import datetime, timedelta
from src.config.settings import SolarConfig


solar_config = SolarConfig()


def _convert_irradiance_to_power(irradiance_values):
    """
    Converte irradiância (W/m2) em potência (W).
    Trata valores nulos provenientes de falhas no modelo meteorológico.
    """
    if not irradiance_values:
        return []
        
    return [
        round(
            (float(g) if g is not None else 0.0) 
            * solar_config.area_m2
            * solar_config.efficiency
            * solar_config.performance_ratio,
            2
        )
        for g in irradiance_values
    ]


def get_solar_forecast(start_date, days=7):
    """
    Busca previsões históricas do modelo GFS.
    """
    dt_start = datetime.strptime(start_date, "%Y-%m-%d")
    dt_end = dt_start + timedelta(days=days)

    url = "https://historical-forecast-api.open-meteo.com/v1/forecast"

    params = {
        "latitude": solar_config.lat,
        "longitude": solar_config.lon,
        "start_date": dt_start.strftime("%Y-%m-%d"),
        "end_date": dt_end.strftime("%Y-%m-%d"),
        "hourly": "global_tilted_irradiance",
        "timezone": solar_config.timezone,
        "tilt": solar_config.tilt,
        "models": "gfs_seamless" 
    }

    response = requests.get(url, params=params, timeout=20)
    data = response.json()

    # Log
    # print("Chaves recebidas no JSON:", data["hourly"].keys())

    # No caso de best_match, a chave geralmente é 'global_tilted_irradiance_best_match'
    key = "global_tilted_irradiance_best_match"
    
    if "hourly" in data and key in data["hourly"]:
        irradiance = data["hourly"][key]
    else:
        # Se não achar a específica, tenta a genérica
        irradiance = data["hourly"].get("global_tilted_irradiance", [])
        if not irradiance:
            print(f"Erro: Nenhuma variável de irradiância encontrada para {start_date}")
            return [0.0] * ((days + 1) * 24)

    return _convert_irradiance_to_power(irradiance)


def get_solar_actual(start_date, days=7):

    dt_start = datetime.strptime(start_date, "%Y-%m-%d")
    dt_end = dt_start + timedelta(days=days)

    url = "https://archive-api.open-meteo.com/v1/archive"

    params = {
        "latitude": solar_config.lat,
        "longitude": solar_config.lon,
        "start_date": dt_start.strftime("%Y-%m-%d"),
        "end_date": dt_end.strftime("%Y-%m-%d"),
        "hourly": "global_tilted_irradiance", # Variável base
        "models": "best_match",               # Modelo que representa a previsão da época
        "timezone": solar_config.timezone,
        "tilt": solar_config.tilt
    }

    response = requests.get(url, params=params, timeout=20)
    data = response.json()
    irradiance = data["hourly"]["global_tilted_irradiance"]
    power = _convert_irradiance_to_power(irradiance)

    return power


def get_real_vs_forecast(start_date, days=7):

    forecast = get_solar_forecast(start_date=start_date, days=days)
    actual = get_solar_actual(start_date=start_date, days=days)
    return {"forecast": forecast, "actual": actual}