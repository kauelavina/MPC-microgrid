from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from influxdb_client import Point
import minimalmodbus

from microgrid_integration.storage.influxdb import Client, BUCKET
from microgrid_integration.utils.decorators import retry, error


@dataclass
class Device:
    """
    Base Modbus device:

    Reads registers (I/O concern)
    (Optionally) persists current `parameters` snapshot (storage concern)
    """

    instrument: minimalmodbus.Instrument
    equipment_type: str = ""
    measurement: str = "LAB"
    bucket: str = BUCKET
    tags: dict[str, str] = field(default_factory=dict)

    # If it has no writer_api, fall back to the shared singleton.
    writer_api: Any | None = None

    parameters: dict[str, float] = field(default_factory=dict)

    # Backwards-compatible shared client
    _client_singleton: Client = field(default_factory=Client, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.writer_api is None:
            self.writer_api = self._client_singleton.write_api()

    @retry(max_retries=5)
    def read_register(self, register: int, decimals: int, function: int = 3, signed: bool = False) -> float:
        return float(self.instrument.read_register(register, decimals, function, signed))

    @error("Failed to send to DB:")
    def write_to_db(self) -> None:
        # No-op if no data
        if not self.parameters:
            return

        p = Point(self.measurement).tag("equipment", self.equipment_type)

        # Extra user-supplied tags (e.g., inverter address, site, etc.)
        for k, v in self.tags.items():
            p = p.tag(k, str(v))

        # Write all fields as one point
        for key, value in self.parameters.items():
            p = p.field(str(key), float(value))

        self.writer_api.write(bucket=self.bucket, record=p)
