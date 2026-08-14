import requests
from datetime import datetime, timedelta
from src.config.settings import RealSolarConfig

solar_config = RealSolarConfig()

def _convert_irradiance_to_power(irradiance_values):
    """Converte irradiância (W/m2) na potência da planta real (W)."""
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

def get_solar_actual(start_date, days=7):
    """
    Busca os dados climáticos REAIS usando a Archive API (ERA5).
    Como as datas do simulador foram recuadas para 2024, devemos
    usar o banco de dados histórico para buscar a radiação.
    """
    dt_start = datetime.strptime(start_date, "%Y-%m-%d")
    dt_end = dt_start + timedelta(days=days)

    # CORREÇÃO: Usando a URL de Arquivo Histórico para dados de 2024
    url = "https://archive-api.open-meteo.com/v1/archive"
    
    params = {
        "latitude": solar_config.lat,
        "longitude": solar_config.lon,
        "start_date": dt_start.strftime("%Y-%m-%d"),
        "end_date": dt_end.strftime("%Y-%m-%d"),
        "hourly": "shortwave_radiation", # A Archive API não suporta 'global_tilted_irradiance' diretamente. 
        "timezone": solar_config.timezone,
        "tilt": solar_config.tilt,
        "azimuth": getattr(solar_config, 'azimuth', 180)
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"Erro ao conectar com a API Actual (Archive): {e}")
        return [0.0] * ((days + 1) * 24)
    
    hourly = data.get("hourly", {})
    irradiance = hourly.get("shortwave_radiation", [])
    
    if not irradiance:
        print(f"Erro: Variável não encontrada na Actual API. Chaves: {list(hourly.keys())}")
        return [0.0] * ((days + 1) * 24)
        
    return _convert_irradiance_to_power(irradiance)


def get_solar_forecast(start_date, days=7):
    """
    Busca o 'Forecast Histórico' usando o modelo best_match,
    conforme validado no script de teste separado.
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
        "azimuth": getattr(solar_config, 'azimuth', 180),
        "models": "best_match"  # O modelo validado no teste
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"Erro na Historical Forecast API: {e}")
        return [0.0] * ((days + 1) * 24)

    # Extrai os dados da mesma forma que no teste bem-sucedido
    hourly = data.get("hourly", {})
    tilt_key = "global_tilted_irradiance"
    
    if tilt_key not in hourly or not hourly[tilt_key]:
        print(f"Aviso: Dados de Forecast não encontrados. Chaves disponíveis: {list(hourly.keys())}")
        return [0.0] * ((days + 1) * 24)
        
    irradiance = hourly[tilt_key]

    return _convert_irradiance_to_power(irradiance)

def get_real_vs_forecast(start_date, days=7):
    forecast = get_solar_forecast(start_date=start_date, days=days)
    actual = get_solar_actual(start_date=start_date, days=days)
    return {"forecast": forecast, "actual": actual}