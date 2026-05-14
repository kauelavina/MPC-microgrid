from dataclasses import dataclass


@dataclass
class Battery:

    capacity_kwh: float
    soc_init: float
    soc_min: float
    soc_max: float
    efficiency: float

    def __post_init__(self):

        self.soc = self.soc_init

    def apply_power(
        self,
        power_w,
        dt_seconds
    ):

        capacity_wh = self.capacity_kwh * 1000

        delta_soc = (
            power_w * dt_seconds
        ) / (
            capacity_wh * 3600
        )

        if power_w >= 0:
            delta_soc *= self.efficiency

        else:
            delta_soc /= self.efficiency

        new_soc = self.soc + delta_soc

        new_soc = max(
            self.soc_min,
            min(self.soc_max, new_soc)
        )

        self.soc = new_soc

        return self.soc