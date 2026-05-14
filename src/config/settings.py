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
class SolarConfig:
    lat: float = -27.5967
    lon: float = -48.5492

    area_m2: float = 35.0
    efficiency: float = 0.20
    performance_ratio: float = 0.80

    timezone: str = "America/Sao_Paulo"
    tilt: int = 25

@dataclass
class HydrogenConfig:
    capacity_kwh: float = 30.0
    h2_init: float = 0.50
    h2_min: float = 0.05
    h2_max: float = 0.95