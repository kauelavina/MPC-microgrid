import numpy as np

from src.data.solar_api import fetch_solar_data
from src.data.demand import generate_demand_profile
from src.data.tariff import generate_tariff
from src.data.interpolation import interpolate_series

from config.settings import (
    SimulationConfig,
    BatteryConfig
)

from dataclasses import dataclass