from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import minimalmodbus

from src.microgrid_integration.devices.base import Device
from src.microgrid_integration.modbus_loader import ModbusRegister, load_deye_table, validate_deye_table
from src.microgrid_integration.utils.decorators import error


@dataclass
class Inverter(Device):
    """
    YAML-driven DEYE inverter.

    Notes:
      - Read registers with decimals=0 and apply (raw * scaling + offset).
      - Group registers are expanded as {f"{name}_{idx}": value}.
    """
    table: list[ModbusRegister] | None = None
    table_by_name: dict[str, ModbusRegister] | None = None

    def __init__(
            self,
            address: int,
            port: str,
            baudrate: int = 9600,
            timeout_s: float = 0.5,
            table_yaml: str | Path = "src/microgrid_integration/config/modbus_table_deye_inverter.yaml",
    ):
        super().__init__()

        self.equipment_type = f"inverter{address}"
        self.instrument = minimalmodbus.Instrument(port, address)
        self.instrument.serial.baudrate = baudrate
        self.instrument.serial.timeout = timeout_s

        self.table = load_deye_table(table_yaml)
        validate_deye_table(self.table)
        self.table_by_name = {r.name: r for r in self.table}

        self.parameters = {}

    # -------- utilities --------

    @staticmethod
    def _apply(raw: float, reg: ModbusRegister) -> float:
        return float(raw) * float(reg.scaling) + float(reg.offset)

    @staticmethod
    def digest_temperature_reading(temperature_from_manual: float) -> float:
        """
        Retrieve the battery bank temperature as stated from the manual and put it into
        a more human-readable format.

        If the reading is 1000, the actual temperature is 0ºC.
        If it is 1200, the actual temperature is 20ºC.
        If it is 800, the actual temperature is -20ºC.
        """
        return (float(temperature_from_manual) - 1000.0) / 10.0

    def _reg(self, name: str) -> ModbusRegister:
        assert self.table_by_name is not None
        if name not in self.table_by_name:
            raise KeyError(f"Register '{name}' not found in YAML table")
        return self.table_by_name[name]

    @error("Failed to read DEYE inverter registers:")
    def update_readings(self) -> dict[str, float]:
        assert self.table is not None

        out: dict[str, float] = {}

        for reg in self.table:
            if reg.is_group:
                assert reg.group is not None
                for idx, addr in reg.group.items():
                    raw = self.read_register(addr, 0, 3, signed=False)
                    out[f"{reg.name}_{idx}"] = self._apply(raw, reg)
            else:
                assert reg.address is not None
                raw = self.read_register(reg.address, 0, 3, signed=reg.signed)
                if reg.name == "battery_temperature":
                    # Your YAML currently has scaling=1 for battery_temperature :contentReference[oaicite:3]{index=3},
                    # but the device uses a manual transform; we keep the transform here.
                    out[reg.name] = self.digest_temperature_reading(raw)
                else:
                    out[reg.name] = self._apply(raw, reg)

        # Grid voltages
        if "grid_voltage_L1" in out:
            out["GridVoltageL1"] = out["grid_voltage_L1"]
        if "grid_voltage_L2" in out:
            out["GridVoltageL2"] = out["grid_voltage_L2"]
        if "grid_voltage_L3" in out:
            out["GridVoltageL3"] = out["grid_voltage_L3"]

        # PV group: map to your previous names (Sun vs Emulator)
        if "pv_panel_power_1" in out:
            out["Sun_PV_Power"] = out["pv_panel_power_1"]
        if "pv_panel_power_2" in out:
            out["Emulator_PV_Power"] = out["pv_panel_power_2"]

        # Grid power
        if "total_grid_power" in out:
            out["Potencia_total_rede"] = out["total_grid_power"]

        # Battery aliases
        if "state_of_charge" in out:
            out["Inverter_Battery_SoC"] = out["state_of_charge"]
        if "battery_temperature" in out:
            out["Inverter_Battery_Temperature"] = out["battery_temperature"]
        if "battery_voltage" in out:
            out["Inverter_Battery_voltage"] = out["battery_voltage"]
        if "battery_power" in out:
            out["Inverter_Battery_power"] = out["battery_power"]
        if "battery_current" in out:
            out["Inverter_Battery_current"] = out["battery_current"]

        self.parameters = out
        return out

    def write_register_by_name(self, name: str, value: int, decimals: int = 0) -> None:
        reg = self._reg(name)
        if reg.is_group:
            raise ValueError(f"'{name}' is a group register; use write_group_register()")
        assert reg.address is not None
        self.instrument.write_register(reg.address, value, decimals)

    def write_group_register(self, group_name: str, interval: int, value: int, decimals: int = 0) -> None:
        reg = self._reg(group_name)
        if not reg.is_group or not reg.group:
            raise ValueError(f"'{group_name}' is not a group register")
        if interval not in reg.group:
            raise ValueError(f"Invalid interval {interval} for group '{group_name}'")
        addr = reg.group[interval]
        self.instrument.write_register(addr, value, decimals)

    def change_system_work_mode(self, mode: int = 0) -> None:
        """
        0 - selling first
        1 - zero export to load
        2 - zero export to CT
        """
        if mode not in (0, 1, 2):
            raise ValueError("Invalid mode. Choose between 0, 1 or 2.")
        self.write_register_by_name("limit_control_function", mode, 0)

    def change_maximum_solar_sell_power(self, value_w: int) -> None:
        self.write_register_by_name("max_sell_power", value_w, 0)

    def enable_solar_sell(self, value: int) -> None:
        # your YAML uses is_pv_solar_sell_enabled :contentReference[oaicite:4]{index=4}
        self.write_register_by_name("is_pv_solar_sell_enabled", value, 0)

    def change_time_of_use_through_the_day_for(self, interval: int, time_of_day: int) -> None:
        if time_of_day < 0 or time_of_day > 2359:
            raise ValueError("Invalid time of day. Choose between 0 and 2359.")
        self.write_group_register("time_of_use_through_the_day", interval, time_of_day, 0)

    def change_time_of_use_battery_output_power_for(self, interval: int, power_w: int) -> None:
        if power_w < 0 or power_w > 8000:
            raise ValueError("Invalid power. Choose between 0 and 8000 W.")
        self.write_group_register("time_of_use_battery_output_power", interval, power_w, 0)

    def change_battery_capacity_through_the_day_for(self, interval: int, capacity_pct: int) -> None:
        if capacity_pct < 0 or capacity_pct > 100:
            raise ValueError("Invalid capacity. Choose between 0 and 100%.")
        self.write_group_register("battery_capacity_through_the_day", interval, capacity_pct, 0)
