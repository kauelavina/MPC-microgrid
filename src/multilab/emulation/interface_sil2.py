import streamlit as st
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import matplotlib.pyplot as plt

import sys
import os
sys.path.append(os.getcwd())

# Importações da estrutura do projeto
from src.multilab.emulation.mock import MockMicrogrid, MockReferencia
from src.multilab.controller import MPCController

st.set_page_config(page_title="Dashboard SIL - Microrrede MPC", layout="wide")
st.title("Painel de simulação microrrede Multilab")

# ==============================================================================
# 1. FUNÇÕES DE EMULAÇÃO REALISTA
# ==============================================================================
def calcular_tarifa_horizonte(janela_timestamps):
    tarifa = np.zeros(len(janela_timestamps))
    for i, dt in enumerate(janela_timestamps):
        hora = dt.hour
        # Tarifa Branca/Ponta padrão
        if 18 <= hora < 21:
            tarifa[i] = 2.5
        elif 7 <= hora < 18:
            tarifa[i] = 1.0
        else:
            tarifa[i] = 0.5
    return tarifa

def gerar_demanda_realista(janela_timestamps):
    demanda = np.zeros(len(janela_timestamps))
    for i, dt in enumerate(janela_timestamps):
        hora = dt.hour
        if 8 <= hora < 18:
            demanda[i] = np.random.uniform(250.0, 550.0) 
            if np.random.random() > 0.85:
                demanda[i] += np.random.uniform(800.0, 1500.0)
        else:
            demanda[i] = np.random.uniform(120.0, 140.0)
    return demanda

def gerar_solar_realista(janela_timestamps, clima="Ensolarado"):
    solar = np.zeros(len(janela_timestamps))
    for i, dt in enumerate(janela_timestamps):
        hora_frac = dt.hour + dt.minute / 60.0
        if 6.5 < hora_frac < 18.5:
            amplitude = 5150.0 if clima == "Ensolarado" else 2000.0
            centro = 12.5
            largura = 2.5 if clima == "Ensolarado" else 3.5
            
            geracao = amplitude * np.exp(-((hora_frac - centro)**2) / (2 * largura**2))
            
            # Mais ruído se estiver nublado
            ruido_max = 0.15 if clima == "Ensolarado" else 0.60
            geracao -= np.random.uniform(0, geracao * ruido_max)
            solar[i] = max(0.0, geracao)
        else:
            solar[i] = 0.0
    return solar

# ==============================================================================
# BARRA LATERAL DE CONFIGURAÇÕES
# ==============================================================================
st.sidebar.header("Parâmetros da planta")
soc_inicial = st.sidebar.slider("SOC Inicial da Bateria (%)", 0, 100, 35, 5)
capacidade_bateria = st.sidebar.number_input("Capacidade do banco (kWh)", 1.0, 100.0, 10.0, 1.0)

# NOVO: Seleção de Tempo e Clima
dias_simulacao = st.sidebar.slider("Tempo de simulação (Dias)", 0.5, 7.0, 1.0, 0.5)
passos_simulacao = int(dias_simulacao * 24 * 4) # 4 passos por hora (15 min)

clima_escolhido = st.sidebar.selectbox("Condição Climática", ["Ensolarado", "Nublado/Chuva"])
horizonte_mpc = st.sidebar.selectbox("Horizonte de predição (N)", [24, 48, 96], index=1)

disparar_simulacao = st.sidebar.button("▶ RODAR SIMULAÇÃO", use_container_width=True)

# ==============================================================================
# LAÇO DE SIMULAÇÃO INTERATIVO
# ==============================================================================
if disparar_simulacao:
    with st.spinner(f"Rodando simulação para {dias_simulacao} dia(s)..."):
        
        microrrede_virtual = MockMicrogrid(battery_capacity_kwh=capacidade_bateria, dt_seconds=900)
        microrrede_virtual.main_inverter.parameters["Inverter_Battery_SoC"] = float(soc_inicial)
        
        meu_mpc = MPCController(
            horizon=horizonte_mpc, 
            dt=900, 
            battery_capacity_kwh=capacidade_bateria, 
            hydrogen_capacity_kwh=10.0
        )
        
        tempo_virtual = datetime.now().replace(hour=0, minute=0, second=0)
        
        dados_finais = {"Tempo": [], "SOC": [], "P_bat": [], "Demanda": [], "P_solar": [], "P_grid": [], "Custo": []}

        custo_acumulado = 0.0

        for k in range(passos_simulacao):
            microrrede_virtual.update_readings()
            actual_soc = float(microrrede_virtual.main_inverter.parameters["Inverter_Battery_SoC"]) / 100.0

            janela_timestamps = [tempo_virtual + timedelta(minutes=i * 15) for i in range(horizonte_mpc)]

            tariff_horizon = calcular_tarifa_horizonte(janela_timestamps)
            solar_horizon = gerar_solar_realista(janela_timestamps, clima_escolhido)
            demanda_horizon = gerar_demanda_realista(janela_timestamps)

            p_net_forecast = list(solar_horizon - demanda_horizon)

            try:
                resultados_mpc = meu_mpc.solve(
                    soc_init=actual_soc,
                    loh_init=0.5,
                    p_net_forecast=p_net_forecast,
                    tariff_horizon=tariff_horizon
                )

                u_bat = resultados_mpc["p_bat"][0:6]
                SOC_ref = resultados_mpc["soc"][1:7]
                p_bat_atual = u_bat[0]

                MockReferencia(u_bat, SOC_ref, microrrede_virtual)

            except Exception as e:
                p_bat_atual = 0.0
                microrrede_virtual.ultima_acao_pbat = 0.0

            # Cálculos do instante atual
            p_grid_atual = p_net_forecast[0] - p_bat_atual
            
            # Calcula o custo da energia comprada no passo (em R$) - Assumindo tarifa em R$/kWh
            # P_grid_atual é W. Para kWh em 15 min: (W / 1000) * 0.25h
            custo_passo = max(0, -p_grid_atual) / 1000.0 * 0.25 * tariff_horizon[0]
            custo_acumulado += custo_passo

            # Se for mais de 1 dia, mostramos Dia e Hora, senão só hora
            if dias_simulacao > 1:
                dados_finais["Tempo"].append(tempo_virtual.strftime("%d - %H:%M"))
            else:
                dados_finais["Tempo"].append(tempo_virtual.strftime("%H:%M"))
                
            dados_finais["SOC"].append(actual_soc * 100.0) 
            dados_finais["P_bat"].append(p_bat_atual)
            dados_finais["Demanda"].append(demanda_horizon[0])
            dados_finais["P_solar"].append(solar_horizon[0])
            dados_finais["P_grid"].append(p_grid_atual)
            dados_finais["Custo"].append(custo_acumulado)

            tempo_virtual += timedelta(minutes=15)

        df = pd.DataFrame(dados_finais)

        st.success("Simulação finalizada!")
        
        # NOVOS KPIs
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("SOC Final", f"{df['SOC'].iloc[-1]:.1f} %")
        col2.metric("Pico Solar", f"{df['P_solar'].max():.1f} W")
        col3.metric("Maior puxada da rede", f"{df['P_grid'].min():.1f} W") # Min porque grid negativo é importação no seu sinal
        col4.metric("Custo Total Operação", f"R$ {custo_acumulado:.2f}")

        st.markdown("### Dinâmica da microrede")

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
        
        ax1.plot(range(len(df)), df["SOC"], color="#1f77b4", linewidth=2.5, label="SOC da Bateria")
        ax1.axhline(90, color="red", linestyle="--", alpha=0.6, label="Limites Segurança")
        ax1.axhline(20, color="red", linestyle="--", alpha=0.6)
        ax1.set_ylabel("SOC (%)", fontsize=10)
        ax1.grid(True, linestyle=":", alpha=0.5)
        ax1.set_ylim(0, 100)
        ax1.legend(loc="upper right", fontsize=9)
        
        ax2.plot(range(len(df)), df["P_solar"], color="#ffc107", linewidth=2, label="Geração Solar (PV)", alpha=0.8)
        ax2.plot(range(len(df)), df["Demanda"], color="#dc3545", linewidth=2, label="Demanda Lab", alpha=0.8)
        ax2.plot(range(len(df)), df["P_bat"], color="#28a745", linewidth=1.5, label="Bateria", drawstyle="steps-post")
        ax2.plot(range(len(df)), df["P_grid"], color="#6c757d", linewidth=1.5, linestyle="-.", label="Rede", drawstyle="steps-post")
        
        ax2.axhline(0, color="black", linestyle="-", alpha=0.4)
        ax2.set_ylabel("Potência (W)", fontsize=10)
        ax2.set_xlabel("Passos de Tempo (15 min)", fontsize=10)
        ax2.grid(True, linestyle=":", alpha=0.5)
        ax2.legend(loc="upper right", fontsize=9)
        
        plt.tight_layout()
        st.pyplot(fig)
        
        with st.expander("Inspecionar dados brutos"):
            st.dataframe(df, use_container_width=True)
else:
    st.info("Ajuste os parâmetros à esquerda e inicie a simulação.")