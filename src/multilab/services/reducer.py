from __future__ import annotations

from src.microgrid_integration.inverter import Inverter
from src.microgrid_integration.utils.decorators import error
from src.microgrid_integration.database import Client, BUCKET
from influxdb_client import Point


class Reducer:
    client = Client()
    write_api = client.write_api()

    def __init__(self, main_inverter: Inverter, child_inverter: Inverter):
        self.main_inverter = main_inverter
        self.child_inverter = child_inverter
        self.reduced_inverter_data: dict[str, float] = {}

    @staticmethod
    def _get(d: dict, *keys: str, default: float = 0.0) -> float:
        for k in keys:
            if k in d:
                return float(d[k])
        return float(default)

    @error("Failed to send to DB:")
    def write_to_db(self):
        m = self.main_inverter.parameters
        c = self.child_inverter.parameters

        self.reduced_inverter_data["reduced_total_load_power"] = (
                self._get(m, "total_load_power", "Total_load_power")
                + self._get(c, "total_load_power", "Total_load_power")
        )

        # PV power: either sum pv_panel_power_* or use legacy Sun/Emulator keys
        pv_m = self._get(m, "pv_panel_power_1", "Sun_PV_Power") + self._get(m, "pv_panel_power_2", "Emulator_PV_Power")
        pv_c = self._get(c, "pv_panel_power_1", "Sun_PV_Power") + self._get(c, "pv_panel_power_2", "Emulator_PV_Power")
        self.reduced_inverter_data["reduced_pv_power_total"] = pv_m + pv_c

        self.reduced_inverter_data["reduced_total_grid_power"] = (
                self._get(m, "total_grid_power", "Potencia_total_rede")
                + self._get(c, "total_grid_power", "Potencia_total_rede")
        )

        for key, value in self.reduced_inverter_data.items():
            self.write_api.write(
                bucket=BUCKET,
                record=Point("LAB")
                .tag("abstract_data_storage", "reducer")
                .field(key, float(value)),
                )

        return self.reduced_inverter_data
