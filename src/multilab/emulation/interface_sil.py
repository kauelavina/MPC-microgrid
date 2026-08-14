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
# 1. FUNÇÕES DE EMULAÇÃO REALISTA (Baseadas no inverter_state_export.csv)
# ==============================================================================
def calcular_tarifa_horizonte(janela_timestamps):
    tarifa = np.zeros(len(janela_timestamps))
    for i, dt in enumerate(janela_timestamps):
        hora = dt.hour
        if 18 <= hora < 21:
            tarifa[i] = 2.5
        elif 7 <= hora < 18:
            tarifa[i] = 1.0
        else:
            tarifa[i] = 0.5
    return tarifa

def gerar_demanda_realista(janela_timestamps):
    """Baseado no CSV: 130W noite, média 400W dia com picos de 1500W"""
    demanda = np.zeros(len(janela_timestamps))
    for i, dt in enumerate(janela_timestamps):
        hora = dt.hour
        if 8 <= hora < 18:
            # Base do dia
            demanda[i] = np.random.uniform(250.0, 550.0) 
            # Simulação de picos de laboratório (equipamentos ligando)
            if np.random.random() > 0.85:
                demanda[i] += np.random.uniform(800.0, 1500.0)
        else:
            # Base noturna do laboratório
            demanda[i] = np.random.uniform(120.0, 140.0)
    return demanda

def gerar_solar_realista(janela_timestamps):
    """Baseado no CSV: Pico de 5150W por volta de 12:30, com ruído de nuvens"""
    solar = np.zeros(len(janela_timestamps))
    for i, dt in enumerate(janela_timestamps):
        hora_frac = dt.hour + dt.minute / 60.0
        if 6.5 < hora_frac < 18.5:
            # Curva de sino (Gaussiana)
            amplitude = 5150.0
            centro = 12.5
            largura = 2.5
            geracao = amplitude * np.exp(-((hora_frac - centro)**2) / (2 * largura**2))
            # Ruído de passagem de nuvens (0 a 15% de queda)
            geracao -= np.random.uniform(0, geracao * 0.15)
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
passos_simulacao = st.sidebar.slider("Janela de simulação (Passos de 15 min)", 24, 192, 96, 24)
horizonte_mpc = st.sidebar.selectbox("Horizonte de predição (N)", [24, 48, 96], index=1)
disparar_simulacao = st.sidebar.button("▶ RODAR SIMULAÇÃO", use_container_width=True)

# ==============================================================================
# LAÇO DE SIMULAÇÃO INTERATIVO
# ==============================================================================
if disparar_simulacao:
    with st.spinner("Rodando otimizações no CasADi..."):
        
        microrrede_virtual = MockMicrogrid(battery_capacity_kwh=capacidade_bateria, dt_seconds=900)
        microrrede_virtual.main_inverter.parameters["Inverter_Battery_SoC"] = float(soc_inicial)
        
        meu_mpc = MPCController(
            horizon=horizonte_mpc, 
            dt=900, 
            battery_capacity_kwh=capacidade_bateria, 
            hydrogen_capacity_kwh=10.0
        )
        
        # Inicia a simulação à meia-noite para vermos um ciclo diário completo
        tempo_virtual = datetime.now().replace(hour=0, minute=0, second=0)
        
        dados_finais = {"Tempo": [], "SOC": [], "P_bat": [], "Demanda": [], "P_solar": [], "P_grid": []}

        for k in range(passos_simulacao):

            # ==========================
            # 1. ATUALIZA A PLANTA FÍSICA E LÊ O ESTADO ATUAL
            # ==========================
            # A planta avança o tempo usando a ação calculada no passo (k-1).
            # No k=0, a última ação é 0, então ele apenas lê o SOC inicial.
            microrrede_virtual.update_readings()
            
            actual_soc = (
                float(
                    microrrede_virtual.main_inverter.parameters["Inverter_Battery_SoC"]
                ) / 100.0
            )

            # ==========================
            # 2. HORIZONTE DE PREVISÃO
            # ==========================
            janela_timestamps = [
                tempo_virtual + timedelta(minutes=i * 15)
                for i in range(horizonte_mpc)
            ]

            tariff_horizon = calcular_tarifa_horizonte(janela_timestamps)
            solar_horizon = gerar_solar_realista(janela_timestamps)
            demanda_horizon = gerar_demanda_realista(janela_timestamps)

            p_net_forecast = list(solar_horizon - demanda_horizon)

            solar_atual = solar_horizon[0]
            demanda_atual = demanda_horizon[0]
            p_net_atual = p_net_forecast[0]

            # ==========================
            # 3. OTIMIZAÇÃO (O CasADi recebe o SOC que acabou de ser lido)
            # ==========================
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

                print(f"\n[Passo {k}] SOC Real = {actual_soc*100:.2f}% | Ação P_bat = {p_bat_atual:.2f} W")
                print(f"Trajetória Prevista CasADi: {np.round(resultados_mpc['soc'][:5]*100, 2)}")

                # Envia o comando de potência u_bat[0] para a planta virtual.
                # A planta NÃO processa isso agora. Ela guardará para usar no update_readings do PASSO k+1.
                MockReferencia(
                    u_bat,
                    SOC_ref,
                    microrrede_virtual
                )

            except Exception as e:
                p_bat_atual = 0.0
                microrrede_virtual.ultima_acao_pbat = 0.0
                print(f"Erro CasADi no Passo {k}:", e)

            # ==========================
            # 4. SALVAMENTO DOS DADOS PARA O GRÁFICO (SINCRONIZADO)
            # ==========================
            p_grid_atual = p_net_atual - p_bat_atual

            dados_finais["Tempo"].append(tempo_virtual.strftime("%H:%M"))
            
            # CORREÇÃO: Salva o actual_soc (O SOC verdadeiro deste exato momento)
            dados_finais["SOC"].append(actual_soc * 100.0) 
            
            dados_finais["P_bat"].append(p_bat_atual)
            dados_finais["Demanda"].append(demanda_atual)
            dados_finais["P_solar"].append(solar_atual)
            dados_finais["P_grid"].append(p_grid_atual)

            tempo_virtual += timedelta(minutes=15)

            print("\n======================")
            print("SOC atual =", actual_soc)
            print("SOC previsto:",np.round(resultados_mpc["soc"][:10], 3))
            print("SOC mínimo previsto =",resultados_mpc["soc"].min())
            print("SOC máximo previsto =",resultados_mpc["soc"].max())

        df = pd.DataFrame(dados_finais)

        print(df["SOC"].min())
        print(df["SOC"].max())

        st.success("Simulação finalizada!")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("SOC final da bateria", f"{microrrede_virtual.main_inverter.parameters['Inverter_Battery_SoC']:.1f} %")
        col2.metric("Pico de geração solar", f"{df['P_solar'].max():.1f} W")
        col3.metric("Maior potência rede", f"{df['P_grid'].max():.1f} W")
        col4.metric("Menor potência rede", f"{df['P_grid'].min():.1f} W")

        st.markdown("### Dinâmica da microrede")

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
        
        ax1.plot(df["Tempo"], df["SOC"], color="#1f77b4", linewidth=2.5, label="SOC da Bateria")
        ax1.axhline(90, color="red", linestyle="--", alpha=0.6, label="Min/Max")
        ax1.axhline(20, color="red", linestyle="--", alpha=0.6)
        ax1.set_ylabel("SOC (%)", fontsize=10)
        ax1.grid(True, linestyle=":", alpha=0.5)
        ax1.set_ylim(0, 100)
        ax1.legend(loc="upper right", fontsize=9)
        
        ax2.plot(df["Tempo"], df["P_solar"], color="#ffc107", linewidth=2, label="Geração Solar (PV)")
        ax2.plot(df["Tempo"], df["Demanda"], color="#dc3545", linewidth=2, label="Demanda lab")
        ax2.step(df["Tempo"], df["P_bat"], color="#28a745", linewidth=1.8, where="post", label="Bateria (P_bat)")
        ax2.step(df["Tempo"], df["P_grid"], color="#6c757d", linewidth=1.5, linestyle="-.", where="post", label="Rede (P_grid)")
        
        ax2.axhline(0, color="black", linestyle="-", alpha=0.4)
        ax2.set_ylabel("Potência (W)", fontsize=10)
        ax2.set_xlabel("Hora do Dia", fontsize=10)
        ax2.grid(True, linestyle=":", alpha=0.5)
        ax2.legend(loc="upper right", fontsize=9)
        
        plt.gca().xaxis.set_major_locator(plt.MaxNLocator(24))
        plt.xticks(rotation=45)
        plt.tight_layout()
        st.pyplot(fig)
        
        with st.expander("Inspecionar dados brutos"):
            st.dataframe(df, use_container_width=True)
else:
    st.info("Ajuste as configurações e rode a simulação. As curvas geradas agora serão réplicas dos dados CSV fornecidos (pico solar de 5000W e demandas médias de 130W-400W).")