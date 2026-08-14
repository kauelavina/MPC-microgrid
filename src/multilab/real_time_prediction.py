import requests
import numpy as np
from datetime import datetime, timedelta
from src.config.settings import RealSolarConfig

solar_config = RealSolarConfig()

def _convert_irradiance_to_power(irradiance_values):
    """Converts the predict irradiation (W/m²) in estimated plant power (W)."""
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

def get_live_solar_forecast():
    """
    Searches the solar radiation prediction in real time (for today and tomorrow)
    using the OpenMeteo forecast API.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    
    params = {
        "latitude": solar_config.lat,
        "longitude": solar_config.lon,
        "hourly": "global_tilted_irradiance",
        "timezone": solar_config.timezone,
        "tilt": solar_config.tilt,
        "azimuth": getattr(solar_config, 'azimuth', 180),
        "forecast_days": 2
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"Erro ao conectar com a API de Forecast Tempo Real: {e}")
        return None
    
    hourly = data.get("hourly", {})
    tilt_key = "global_tilted_irradiance"
    
    if tilt_key not in hourly or not hourly[tilt_key]:
        print(f"Aviso: global_tilted_irradiance não encontrado. Chaves: {list(hourly.keys())}")
        return None
        
    times = hourly["time"]  # Lista de strings ISO e.g. "2026-06-02T00:00"
    powers = _convert_irradiance_to_power(hourly[tilt_key])
    
    return times, powers

def calcular_tarifa_horizonte(janela_timestamps):
    """Gera o vetor de tarifas correspondente a cada timestamp do horizonte."""
    tarifa = np.zeros(len(janela_timestamps))
    for i, dt in enumerate(janela_timestamps):
        hora = dt.hour
        if 18 <= hora < 21:
            tarifa[i] = 2.5
        elif 7 <= hora < 18:
            tarifa[i] = 1.0
        else:
            tarifa[i] = 0.5
    return list(tarifa)

def generate_demand(janela_timestamps):
    """Gera o perfil de demanda (2000W dia / 500W noite) baseado nos timestamps."""
    demanda = np.zeros(len(janela_timestamps))
    for i, dt in enumerate(janela_timestamps):
        hora = dt.hour
        if 8 <= hora < 18:
            demanda[i] = 2000.0
        else:
            demanda[i] = 500.0
    return demanda

def get_prevision(horizonte=48, dt_minutos=15):
    """
    Função principal executada em tempo real pelo loop do MPC.
    Mapeia a previsão horária da API para passos de 15 minutos a partir do 'agora'.
    """
    agora = datetime.now()
    
    # Cria a lista de timestamps do horizonte do MPC (passos de 15 min)
    janela_timestamps = [agora + timedelta(minutes=i * dt_minutos) for i in range(horizonte)]
    
    # Busca dados da API de tempo real
    api_result = get_live_solar_forecast()
    
    if api_result is None:
        print("Falha crítica na previsão climática. Utilizando perfil de segurança zerado.")
        solar_forecast_15min = np.zeros(horizonte)
    else:
        api_times, api_powers = api_result
        
        # Converte o tempo inicial da API para objeto datetime
        api_start_dt = datetime.strptime(api_times[0], "%Y-%m-%dT%H:%M")
        
        # Mapeia os tempos da API
        horas_api = np.arange(len(api_powers))
        
        # Mapeia os tempos do horizonte
        horas_horizonte = []
        for dt in list(janela_timestamps):
            delta_decorrido = dt - api_start_dt
            horas_horizonte.append(delta_decorrido.total_seconds() / 3600.0)
            
        horas_horizonte = np.array(horas_horizonte)
        
        # Interpolação linear dos pontos horários da API para os pontos de 15 min do MPC
        solar_forecast_15min = np.interp(horas_horizonte, horas_api, api_powers)
    
    # demanda e custo da tarifa
    demand_forecast_15min = generate_demand(janela_timestamps)
    tariff_horizon = calcular_tarifa_horizonte(janela_timestamps)
    
    # Calcula P_net (geração Solar - demanda) - sem eólica
    p_net_forecast = solar_forecast_15min - demand_forecast_15min
    
    return list(p_net_forecast), tariff_horizon