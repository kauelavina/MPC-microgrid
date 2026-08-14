import sys
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Sobe 3 níveis: new -> api -> src -> mpc_microgrid
project_root = Path(__file__).resolve().parents[3]
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

# Encontra a raiz do projeto e adiciona ao path do Python
project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

# Importando os seus modelos de API que já fazem a separação correta
from src.api.weather_api import get_solar_actual, get_solar_forecast

def compare_real_vs_forecast_7_days():
    # Configuração do período (7 dias)
    # start_date = "2025-02-01"
    start_date = '2025-07-15'
    dias_simulacao = 7
    
    print(f"=== COMPARANDO DADOS REAIS VS PREVISÃO (7 DIAS) ===")
    print(f"Data Inicial: {start_date}\n")
    
    print("Buscando dados REAIS (ERA5) através da sua API...")
    api_real = get_solar_actual(start_date=start_date, days=dias_simulacao)
    
    print("Buscando dados de PREVISÃO através da sua API...")
    api_forecast = get_solar_forecast(start_date=start_date, days=dias_simulacao)
    
    # Proteção caso a API retorne vazio
    if not api_real or not api_forecast:
        print("\nErro: Uma das chamadas retornou vazio. Verifique a weather_api.py.")
        return

    # Validação e alinhamento dos tamanhos
    tamanho_menor = min(len(api_real), len(api_forecast))
    if tamanho_menor == 0:
        print("\nErro: Lista de dados vazia. Abortando.")
        return
        
    api_real = api_real[:tamanho_menor]
    api_forecast = api_forecast[:tamanho_menor]
    
    print(f"Sucesso! {tamanho_menor} pontos horários processados.")

    # Cria eixo de tempo horário
    t_api = pd.date_range(
        start=f"{start_date} 00:00", 
        periods=tamanho_menor, 
        freq="h", 
        tz="America/Sao_Paulo"
    )
    
    # --- PLOTAGEM ---
    plt.figure(figsize=(14, 7))
    
    # Plota a linha Real
    plt.plot(t_api, api_real, label="Clima Real Estimado (API Atual)", 
             color="blue", alpha=0.7, linewidth=2)
             
    # Plota a linha Prevista
    plt.plot(t_api, api_forecast, label="Previsão Meteorológica (Historical Forecast)", 
             color="green", linestyle="--", linewidth=2)
    
    # Detalhes do Gráfico
    plt.title("Comparativo: Real vs. Previsto (7 Dias)")
    plt.ylabel("Potência/Irradiância")
    plt.xlabel("Data / Hora")
    plt.grid(True, alpha=0.4)
    plt.legend(loc="upper right")
    
    # Ajusta o eixo X para facilitar a leitura dos dias
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    compare_real_vs_forecast_7_days()