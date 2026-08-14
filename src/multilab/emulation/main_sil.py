import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt  # <-- NOVO IMPORT

from src.multilab.emulation.mock import MockMicrogrid, MockReferencia
from src.multilab.controller import MPCController
from src.multilab.real_time_prediction import get_prevision

def simular_ambiente_sil():
    print("=== INICIANDO SIMULAÇÃO SOFTWARE-IN-THE-LOOP (SIL) ===")
    
    horizonte_mpc = 48
    passos_totais_teste = 96  
    
    microrrede_virtual = MockMicrogrid(battery_capacity_kwh=10.0, dt_seconds=900)
    meu_mpc = MPCController(horizon=horizonte_mpc, dt=900, battery_capacity_kwh=10.0, hydrogen_capacity_kwh=10.0)
    
    tempo_virtual = datetime.now()
    
    historico_soc = []
    historico_pbat = []
    historico_tempo = []  # <-- NOVO: Histórico de tempo para o eixo X

    for k in range(passos_totais_teste):
        # 1. Leitura do estado emulado
        microrrede_virtual.update_readings()
        actual_soc = float(microrrede_virtual.main_inverter.parameters["Inverter_Battery_SoC"]) / 100.0
        
        historico_soc.append(actual_soc * 100.0)
        historico_tempo.append(tempo_virtual)  # <-- Salva o timestamp atual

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
            print(f"[Erro Solver] Passo {k}: {e}")
            status_solucao = "FALHA"
            break

        if status_solucao == "OPTIMAL":
            SOC_ref = resultados_mpc["soc"][1:7]
            u_bat = resultados_mpc["p_bat"][0:6]
            
            historico_pbat.append(u_bat[0])
            MockReferencia(u_bat, SOC_ref, microrrede_virtual)
        else:
            historico_pbat.append(0.0)
            microrrede_virtual.ultima_acao_pbat = 0.0
            
        tempo_virtual += timedelta(minutes=15)
        
    print("\n=== SIMULAÇÃO CONCLUÍDA ===")
    
    # ==============================================================================
    # GERADOR DE GRÁFICOS (MATPLOTLIB)
    # ==============================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    
    # Gráfico 1: Estado de Carga (SOC)
    ax1.plot(historico_tempo, historico_soc, label="SOC Real Emulado", color="blue", linewidth=2)
    ax1.axhline(90, color="red", linestyle="--", label="Limite Máx (90%)")
    ax1.axhline(20, color="red", linestyle="--", label="Limite Mín (20%)")
    ax1.set_ylabel("Estado de Carga - SOC (%)")
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="upper right")
    ax1.set_title("Resultados da Simulação SIL - Perfil de 24h")

    # Gráfico 2: Potência da Bateria
    ax2.step(historico_tempo, historico_pbat, label="Potência da Bateria (P_bat)", color="green", where="post", linewidth=1.5)
    ax2.axhline(0, color="black", linestyle="-", alpha=0.3)
    ax2.set_ylabel("Potência (W)")
    ax2.set_xlabel("Hora do Dia")
    ax2.grid(True, linestyle=":", alpha=0.6)
    ax2.legend(loc="upper right")
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    simular_ambiente_sil()