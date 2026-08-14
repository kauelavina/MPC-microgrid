"""
TODO: adicionar sumário do script no formato de references/google_style_ref.py
"""

import requests
from datetime import date, timedelta, datetime
from zoneinfo import ZoneInfo
import pandas as pd
import os

# ---------------- CONFIGURAÇÕES BÁSICAS ---------------- #

# Coordenadas de Florianópolis
LAT = -27.5967
LON = -48.5492
# Timezone local
TZ = "America/Sao_Paulo"


# ---------------- FUNÇÕES AUXILIARES ---------------- #

def compute_start_end_dates(years_back: int = 5, delay_days: int = 5) -> tuple[str, str]:
    """Calcula datas inicial e final para consulta ao histórico.

    A data inicial é a data de hoje, retrocedendo `years_back` anos
    (ajustando 29/02 para 28/02 quando necessário). A data final é
    a data de hoje menos `delay_days`.

    Parameters
    ----------
    years_back : int, optional
        Número de anos a retornar para trás a partir da data atual.
    delay_days : int, optional
        Defasagem em dias entre a data atual e a data final
        (para garantir que o histórico já esteja consolidado).

    Returns
    -------
    start_date : str
        Data inicial em formato ISO (YYYY-MM-DD).
    end_date : str
        Data final em formato ISO (YYYY-MM-DD).
    """
    today = date.today()
    try:
        start = today.replace(year=today.year - years_back)
    except ValueError:
        # Ex.: 29/02 -> 28/02
        start = today.replace(month=2, day=28, year=today.year - years_back)
    end = today - timedelta(days=delay_days)
    return start.isoformat(), end.isoformat()


# ---------------- HISTÓRICO (ÚLTIMOS 5+ ANOS) ---------------- #

def get_historical_solar_data(
    lat: float = LAT,
    lon: float = LON,
    years_back: int = 5,
) -> pd.DataFrame:
    """Baixa histórico horário de variáveis meteorológicas e radiação solar.

    Utiliza a API de histórico da Open-Meteo para obter pelo menos
    `years_back` anos de dados horários para a coordenada informada
    (latitude/longitude), no fuso `TZ`. São incluídas variáveis
    meteorológicas e componentes de radiação, bem como colunas de
    energia horária estimada em kWh/m².

    Parameters
    ----------
    lat : float, optional
        Latitude em graus decimais.
    lon : float, optional
        Longitude em graus decimais.
    years_back : int, optional
        Número mínimo de anos de histórico a partir da data atual.

    Returns
    -------
    df_hourly : pandas.DataFrame
        DataFrame com série horária contendo:
        - coluna ``time`` (datetime, horário local)
        - variáveis meteorológicas
        - componentes de radiação solar (W/m²)
        - colunas adicionais *_kWhm2 com energia horária estimada.
    """
    start_date, end_date = compute_start_end_dates(years_back=years_back)

    hourly_vars = [
        "temperature_2m",
        "relative_humidity_2m",
        "precipitation",
        "wind_speed_10m",
        "cloud_cover",
        "shortwave_radiation",
        "direct_radiation",
        "diffuse_radiation",
        "direct_normal_irradiance",
        "global_tilted_irradiance",
        "sunshine_duration",
    ]

    daily_vars = [
        "shortwave_radiation_sum",
        "precipitation_sum",
    ]

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": ",".join(hourly_vars),
        "daily": ",".join(daily_vars),
        "timezone": TZ,
        # Exemplo de painel: 25° de inclinação, azimute 0° (voltado para o sul)
        "tilt": 25,
        "azimuth": 0,
    }

    url = "https://archive-api.open-meteo.com/v1/archive"
    resp = requests.get(url, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    hourly = data["hourly"]
    df_hourly = pd.DataFrame(hourly)
    df_hourly["time"] = pd.to_datetime(df_hourly["time"])

    # Energia horária em kWh/m² = irradiância média (W/m²) * 1h / 1000
    for col in [
        "shortwave_radiation",
        "direct_radiation",
        "diffuse_radiation",
        "direct_normal_irradiance",
        "global_tilted_irradiance",
    ]:
        if col in df_hourly.columns:
            df_hourly[col + "_kWhm2"] = df_hourly[col] / 1000.0

    return df_hourly


# ---------------- PREVISÃO (JANELA +/- HORAS EM TORNO DO AGORA) ---------------- #

def get_today_solar_forecast(
    lat: float = LAT,
    lon: float = LON,
    hours_ahead: int = 8,
    past_hours: int = 4,
    tilt: float = 25,
    azimuth: float = 0,
) -> pd.DataFrame:
    """Retorna previsão horária de radiação solar em torno do horário atual.

    A janela retornada inclui, no mínimo:

    - ``past_hours`` horas anteriores ao momento atual;
    - ``hours_ahead`` horas à frente do momento atual.

    Os dados são obtidos da API de previsão da Open-Meteo, incluindo
    componentes de radiação solar e uma estimativa de energia horária
    em kWh/m².

    Parameters
    ----------
    lat : float, optional
        Latitude em graus decimais.
    lon : float, optional
        Longitude em graus decimais.
    hours_ahead : int, optional
        Quantidade de horas futuras em relação ao momento atual
        a serem incluídas.
    past_hours : int, optional
        Quantidade de horas anteriores ao momento atual a serem incluídas
        (usado para controle preditivo).
    tilt : float, optional
        Inclinação do painel fotovoltaico em graus.
    azimuth : float, optional
        Azimute do painel em graus (0° = sul no hemisfério sul, convenção da API).

    Returns
    -------
    df : pandas.DataFrame
        DataFrame com série horária contendo:
        - coluna ``time`` (datetime em horário local, sem timezone)
        - componentes de radiação solar (W/m²)
        - coluna ``is_day`` e demais variáveis horárias retornadas
        - colunas *_kWhm2 com energia horária estimada.
    """
    hourly_vars = [
        "shortwave_radiation",
        "direct_radiation",
        "diffuse_radiation",
        "direct_normal_irradiance",
        "global_tilted_irradiance",
        "sunshine_duration",
        "is_day",
    ]

    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": ",".join(hourly_vars),
        "timezone": TZ,
        # Controla a janela relativa ao "agora":
        "past_hours": past_hours,
        "forecast_hours": hours_ahead,
        "tilt": tilt,
        "azimuth": azimuth,
    }

    url = "https://api.open-meteo.com/v1/forecast"
    resp = requests.get(url, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    hourly = data["hourly"]
    df = pd.DataFrame(hourly)
    df["time"] = pd.to_datetime(df["time"])

    # Converte irradiâncias para energia horária kWh/m²
    for col in [
        "shortwave_radiation",
        "direct_radiation",
        "diffuse_radiation",
        "direct_normal_irradiance",
        "global_tilted_irradiance",
    ]:
        if col in df.columns:
            df[col + "_kWhm2"] = df[col] / 1000.0

    # Filtra exatamente a janela [agora - past_hours, agora + hours_ahead]
    now_local = datetime.now(ZoneInfo(TZ)).replace(tzinfo=None)
    start_window = now_local - timedelta(hours=past_hours)
    end_window = now_local + timedelta(hours=hours_ahead)

    mask = (df["time"] >= start_window) & (df["time"] <= end_window)
    df = df.loc[mask].reset_index(drop=True)

    return df


# ---------------- PROGRAMA PRINCIPAL ---------------- #

if __name__ == "__main__":
    cwd = os.getcwd()
    print("Diretório de trabalho atual:", cwd)

    # ------ HISTÓRICO ------ #
    print("\nBaixando histórico (isso pode demorar alguns segundos)...")
    hist = get_historical_solar_data(years_back=5)
    print(hist.head())
    print(f"\nHistórico baixado com {len(hist)} registros horários.")

    hist_path = os.path.join(cwd, "historico_florianopolis_5anos.csv")
    hist.to_csv(hist_path, index=False)
    print("Histórico salvo em:", hist_path)

    # ------ PREVISÃO (INCLUINDO 4 HORAS PARA TRÁS) ------ #
    print("\nPrevisão de energia solar (4 horas para trás e próximas 8 horas):")
    fc = get_today_solar_forecast(hours_ahead=8, past_hours=4)
    print(fc)

    fc_path = os.path.join(cwd, "previsao_solar_florianopolis_hoje.csv")
    fc.to_csv(fc_path, index=False)
    print("Previsão salva em:", fc_path)