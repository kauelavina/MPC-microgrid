import numpy as np

class MockInverter:
    def __init__(self, address):
        self.address = address
        # Estado inicial emulado
        self.parameters = {
            "Inverter_Battery_SoC": 30.0,  # Começa em 30%
            "Sun_PV_Power": 0.0,
            "Total_load_power": 0.0
        }

    def change_max_pv_power(self, power):
        pass

    def change_system_work_mode(self, mode):
        pass

    def time_of_use_selling_enabled(self, status):
        pass

    def change_time_of_use_through_the_day_for(self, period, time_val):
        pass

    def change_time_of_use_battery_output_power_for(self, period, power_val):
        pass

    def change_battery_capacity_through_the_day_for(self, period, soc_val):
        pass


class MockMicrogrid:
    def __init__(self, battery_capacity_kwh=10.0, dt_seconds=900):
        self.main_inverter = MockInverter(address=1)
        self.child_inverter = MockInverter(address=2)
        
        # Parâmetros físicos para atualização da dinâmica
        self.dt = dt_seconds
        self.cap_wh = battery_capacity_kwh * 1000.0
        # Fator de conversão: delta_SOC = (P * dt) / (Capacidade * 3600) * 100
        self.B_bat = (self.dt / (self.cap_wh * 3600.0)) * 100.0
        
        # Última ação de potência gravada pelo controlador
        self.ultima_acao_pbat = 0.0

    def update_readings(self):
        """
        Emula a passagem do tempo e a atualização do SOC com base 
        na última ação de controle calculada pelo MPC.
        """
        soc_atual = self.main_inverter.parameters["Inverter_Battery_SoC"]
        
        # Atualiza o SOC usando a dinâmica discreta (Euler à frente)
        # Se P_bat for positivo (carregando), o SOC aumenta.
        novo_soc = soc_atual + self.B_bat * self.ultima_acao_pbat
        
        # Saturação física da bateria (limites rígidos de proteção)
        novo_soc = np.clip(novo_soc, 0.0, 100.0)
        
        self.main_inverter.parameters["Inverter_Battery_SoC"] = novo_soc

    def write_to_db(self):
        pass


class MockReferencia:
    def __init__(self, u, SOC, microrrede_emulada):
        """
        Intercepta os comandos enviados pelo main e aplica diretamente
        no integrador numérico da microrrede emulada.
        """
        self.falhas = []
        # O inversor real usa abs(u), mas para a dinâmica precisamos saber se carrega ou descarrega.
        # Vamos assumir a convenção do seu solver CasADi (ajuste o sinal se necessário)
        p_bat_proximo_passo = u[0] 
        
        # Repassa a ação para a planta emulada atualizar no próximo ciclo
        microrrede_emulada.ultima_acao_pbat = p_bat_proximo_passo