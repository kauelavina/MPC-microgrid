from src.multilab.utils.decorators import error
from src.multilab.devices.inverter import Inverter
from src.multilab.services.reducer import Reducer


class Microgrid:

    def __init__(self):
        self.main_inverter = Inverter(address=1)
        self.child_inverter = Inverter(address=2)

        self.reducer = Reducer(self.main_inverter, self.child_inverter)

    @error("Failed to read:")
    def update_readings(self):
        self.main_inverter.update_readings()
        self.child_inverter.update_readings()

    @error("Failed to send:")
    def write_to_db(self):
        self.main_inverter.write_to_db()
        self.child_inverter.write_to_db()

        self.reducer.write_to_db()
