from dataclasses import dataclass


@dataclass
class BatteryConfig:
    capacity_kwh: float = 5.0
    soc_init: float = 0.25
    soc_min: float = 0.20
    soc_max: float = 0.90
    soc_ref: float = 0.80
    eta: float = 0.95


@dataclass
class SimulationConfig:
    ts: int = 900
    horizon: int = 12
    n_days: int = 7
    secs_per_day: int = 86400


@dataclass
class RealSolarConfig:
    lat: float = -27.5967
    lon: float = -48.5492

    # Parâmetros reais (10 placas de 550W e 11 de 570W))
    area_m2: float = 54.24
    efficiency: float = 0.217
    
    # Fator de derating (perdas por temperatura, poeira, cabeamento e inversor)
    # Como o datasheet aponta Pmax Temp Coeff de -0.35%/°C, estimamos 0.80
    performance_ratio: float = 0.80

    timezone: str = "America/Sao_Paulo"
    tilt: int = 25
    azimuth: int = 180


@dataclass
class GenericSolarConfig:
    lat: float = -27.5967
    lon: float = -48.5492

    area_m2: float = 35.0
    efficiency: float = 0.20
    performance_ratio: float = 0.80

    timezone: str = "America/Sao_Paulo"
    tilt: int = 25
    azimuth: int = 180


@dataclass
class HydrogenConfig:
    capacity_kwh: float = 30.0
    h2_init: float = 0.50
    h2_min: float = 0.05
    h2_max: float = 0.95


@dataclass
class BatteryRealConfig:
    # Baterias Unipower LFP 48V 100Ah (5 unidades)
    capacity_kwh: float = 25.0       # 5 módulos de 5 kWh
    soc_min: float = 0.20            # 80% DOD máximo
    soc_max: float = 0.95
    max_charge_kw: float = 24.0      # Potência de carga máx (100A * 48V * 5)
    max_discharge_kw: float = 24.0   # Potência de descarga máx
    efficiency_charge: float = 0.98  # Eficiência de recarga típica (98% datasheet)
    efficiency_discharge: float = 0.98
    initial_soc: float = 0.3


@dataclass
class HydrogenRealConfig:
    # Tanques MyH2 10000 (2 unidades)
    capacity_kg: float = 1.666      #(2*833g cada)
    capacity_kwh: float = 55.53     # Capacidade equivalente em energia (usando LHV de 33.33 kWh/kg) 
    loh_min: float = 0.20
    loh_max: float = 0.95
    max_pressure_bar: float = 30.0      # Limite operacional de pressão
    initial_loh: float = 0.3        # 30% da capacidade