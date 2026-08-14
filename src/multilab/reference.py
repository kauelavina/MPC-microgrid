from datetime import datetime, timedelta


class Referencia:
    def __init__(self, u, SOC, microrrede):
        self.microrrede = microrrede
        self.falhas = []
        self.u = abs(u)
        self.SOC = SOC
        self._horario()
        self._potencia()
        self._capacidade()

    def _horario(self, dt=None):
        if dt is None:
            dt = datetime.now() - timedelta(minutes=5)
        minutos_adiante = 20

        for n in range(1, 7):
            try:
                horario = int(dt.strftime("%H%M"))
                self.microrrede.main_inverter.change_time_of_use_through_the_day_for(
                    n, horario
                )
                dt += timedelta(minutes=minutos_adiante)
            except Exception as e:
                print(
                    f"FALHA NA COMUNICAÇÃO ao tentar configurar o horario no período {n}: {e}"
                )
                self.falhas.append(n)

    def _potencia(self):
        for n in range(1, 4):
            try:
                self.microrrede.main_inverter.change_time_of_use_battery_output_power_for(
                    n, self.u[n - 1]
                )
            except Exception as e:
                print(
                    f"FALHA NA COMUNICAÇÃO ao tentar configurar a potencia no período {n}: {e}"
                )
                self.falhas.append(n)

    def _capacidade(self):
        for n in range(1, 4):
            try:
                self.microrrede.main_inverter.change_battery_capacity_through_the_day_for(
                    n, self.SOC[n - 1]
                )
            except Exception as e:
                print(
                    f"FALHA NA COMUNICAÇÃO ao tentar configurar a capacidade no período {n}: {e}"
                )
                self.falhas.append(n)
