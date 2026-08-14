import requests
from datetime import datetime, timedelta

def get_real_vs_forecast(start_date, days):
    """
    Busca dados de radiação solar previstos e reais na API Open-Meteo,
    converte para potência estimada e retorna dicionário compatível com MATLAB.
    """
    # Coordenadas do Laboratório (Florianópolis)
    lat = -27.5967
    lon = -48.5492
    
    # Calcula a data final com base nos dias pedidos pelo MATLAB
    try:
        # Usa variáveis separadas para manter a string start_date_str intacta
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = start_dt + timedelta(days=days - 1)
        end_date_str = end_dt.strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Formato de data inválido: {start_date}. Use YYYY-MM-DD.")

    # URLs da Open-Meteo
    url_real = "https://archive-api.open-meteo.com/v1/archive"
    url_forecast = "https://historical-forecast-api.open-meteo.com/v1/forecast"
    
    base_params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,  # Agora passa a string corretamente
        "end_date": end_date_str,
        "hourly": "global_tilted_irradiance",
        "timezone": "America/Sao_Paulo",
        "tilt": 25,
        "azimuth": 180
    }

    try:
        # 1. Busca os dados Reais (ERA5)
        res_real = requests.get(url_real, params=base_params, timeout=15)
        res_real.raise_for_status()
        data_real = res_real.json()
        irr_real = [float(v) if v is not None else 0.0 for v in data_real["hourly"]["global_tilted_irradiance"]]

        # 2. Busca os dados de Previsão (GFS_SEAMLESS)
        params_fcst = base_params.copy()
        params_fcst["models"] = "gfs_seamless"  # Modelo atualizado
        res_fcst = requests.get(url_forecast, params=params_fcst, timeout=15)
        res_fcst.raise_for_status()
        data_fcst = res_fcst.json()
        
        # Garante que a chave dinâmica da API seja encontrada para o GFS
        tilt_key_fcst = "global_tilted_irradiance_gfs_seamless"
        if tilt_key_fcst not in data_fcst["hourly"]:
            tilt_key_fcst = "global_tilted_irradiance"
            
        irr_fcst = [float(v) if v is not None else 0.0 for v in data_fcst["hourly"][tilt_key_fcst]]

    except Exception as e:
        # Se a rede cair, o MATLAB vai capturar esse erro no bloco try/catch
        raise RuntimeError(f"Erro ao comunicar com a API Open-Meteo: {e}")

    # 3. Tratamento de Segurança para o MATLAB (Alinhamento de matrizes)
    min_len = min(len(irr_real), len(irr_fcst))
    irr_real = irr_real[:min_len]
    irr_fcst = irr_fcst[:min_len]

    # 4. Conversão de Irradiância (W/m²) para Potência (W)
    AREA_EFF_MULTIPLIER = 4.0 
    
    power_real = [v * AREA_EFF_MULTIPLIER for v in irr_real]
    power_fcst = [v * AREA_EFF_MULTIPLIER for v in irr_fcst]

    # Retorna o dict no formato limpo que o MATLAB entende
    return {
        "actual": power_real,
        "forecast": power_fcst
    }