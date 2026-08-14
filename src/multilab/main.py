import asyncio
from datetime import datetime

from src.multilab.microgrid import Microgrid
from src.multilab.reference import Referencia
from src.multilab.controller import MPCController
from multilab.real_time_prediction import get_prevision

# from microgrid_integration.presentation.tables import display_table_from

microrrede = Microgrid()

# CONFIGS
microrrede.main_inverter.change_max_pv_power(5000)
microrrede.main_inverter.change_system_work_mode(0)  # Selling first.

meu_mpc = MPCController(
    horizon=48, 
    dt=900, 
    battery_capacity_kwh=10.0, 
    hydrogen_capacity_kwh=10.0
)

async def main():

    ultima_execucao = 0

    while 1:
        print("Main loop running...")
        currentDateAndTime = datetime.now()
        print("The current date and time is", currentDateAndTime)

        microrrede.update_readings()

        # main_inverter_table = display_table_from(microrrede.main_inverter)
        # print(main_inverter_table)
        # child_inverter_table = display_table_from(microrrede.child_inverter)
        # print(child_inverter_table)

        if datetime.now().minute % 15 == 0 and datetime.now().minute != ultima_execucao:
            print("15 minutes mark reached!")

            actual_soc = microrrede.main_inverter.parameters["Inverter_Battery_SoC"]
            print("SOC", actual_soc)

            # solver com SOC em p.u. (0 a 1)
            soc_pu = float(actual_soc) / 100.0

            p_net_forecast, tariff_horizon = get_prevision(horizonte=48)

            try:
                resultados_mpc = meu_mpc.solve(
                    soc_init=soc_pu, 
                    loh_init=0.5, 
                    p_net_forecast=p_net_forecast, 
                    tariff_horizon=tariff_horizon
                )
                status = "OPTIMAL"
            except:
                status = "FALHA"

            # envio do controle para a rede
            if status != "OPTIMAL":
                print("Solução não ótima (status: {})! Ação de segurança ativada.".format(status))
                microrrede.main_inverter.time_of_use_selling_enabled(0)
            else:
                # SOC em porcentagem para inversor (0 a 100)
                SOC_ref_pu = resultados_mpc["soc"][1:7]
                SOC_ref = [round(float(s) * 100.0, 1) for s in SOC_ref_pu]
                
                u_bat_watts = resultados_mpc["p_bat"][0:6]
                # se for em kW
                # u_bat = [round(float(u) / 1000.0, 2) for u in u_bat_watts]
                u = [round(float(x), 2) for x in u_bat_watts]

                print("SOC1", SOC_ref)
                print("u as ", u)
                
                # microrrede.inverter.time_of_use_selling_enabled(0b11111111)  # Enable all days of the week.
                ref = Referencia(u, SOC_ref, microrrede)
                if ref.falhas:
                    print(f"Houve falha na configuração dos seguintes períodos: {ref.falhas}")

            # Atualiza variaveis
            ultima_execucao = datetime.now().minute

        microrrede.write_to_db()
        print()

        await asyncio.sleep(10)

if __name__ == "__main__":
    asyncio.run(main())