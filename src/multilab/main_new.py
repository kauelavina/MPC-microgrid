import asyncio
from datetime import datetime

from src.multilab.microgrid import Microgrid
from src.multilab.reference import Referencia
# from microgrid_integration.presentation.tables import display_table_from

from src.multilab.controller import MPCController
from multilab.real_time_prediction import get_prevision


microrrede = Microgrid()

# CONFIGS
microrrede.main_inverter.change_max_pv_power(5000)
microrrede.main_inverter.change_system_work_mode(0)  # Selling first.

horizonte_mpc = 48
meu_mpc = MPCController(
    horizon=horizonte_mpc, 
    dt=900,                      
    battery_capacity_kwh=10.0,   
    hydrogen_capacity_kwh=10.0   
)

async def main():
    ultima_execucao = -1 
    
    while 1:
        minuto_atual = datetime.now().minute
        
        if minuto_atual % 15 == 0 and minuto_atual != ultima_execucao:
            print("Main loop running...")
            currentDateAndTime = datetime.now()
            print("The current date and time is", currentDateAndTime)
            
            microrrede.update_readings()
            
            # table = display_table_from(microrrede.main_inverter)
            # print(table)
            
            actual_soc = float(microrrede.main_inverter.parameters["Inverter_Battery_SoC"]) / 100.0
            print("SOC", actual_soc)
            
            p_net_forecast, tariff_horizon = get_prevision(horizonte=horizonte_mpc)
            
            try:
                resultados_mpc = meu_mpc.solve(
                    soc_init=actual_soc, 
                    loh_init=0.5, 
                    p_net_forecast=p_net_forecast, 
                    tariff_horizon=tariff_horizon
                )
                status_solucao = "OPTIMAL"
            except Exception as e:
                print(f"Solver Error: {e}")
                status_solucao = "FALHA"

            if status_solucao != "OPTIMAL":
                print("Solução não ótima (status: FALHA)! Ação de segurança ativada.")
                microrrede.main_inverter.time_of_use_selling_enabled(0)
            else:
                SOC_ref_pu = resultados_mpc["soc"][1:7]
                SOC_ref = [round(float(s) * 100.0, 1) for s in SOC_ref_pu]
                
                u_bat_watts = resultados_mpc["p_bat"][0:6]
                u_bat = [round(float(u), 2) for u in u_bat_watts]
                
                print("SOC1", SOC_ref)
                print("u as", u_bat)
                
                # microrrede.main_inverter.time_of_use_selling_enabled(0b11111111)  # Enable all days of the week.
                ref = Referencia(u_bat, SOC_ref, microrrede)
                if ref.falhas:
                    print(f"Houve falha na configuração dos seguintes períodos: {ref.falhas}")
            
            ultima_execucao = minuto_atual

            microrrede.write_to_db()
            print()

        await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(main())