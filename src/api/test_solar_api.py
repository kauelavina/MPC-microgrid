import sys
import os

# Adiciona a raiz do projeto (mpc_microgrid) ao caminho de busca do Python
root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if root_path not in sys.path:
    sys.path.insert(0, root_path)

import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
from src.api.weather_api import get_real_vs_forecast


def run_solar_comparison_test(test_dates):
    """
    Roda a comparação para múltiplas datas e plota os resultados.
    """
    n_tests = len(test_dates)
    fig, axes = plt.subplots(n_tests, 1, figsize=(12, 4 * n_tests), sharex=False)
    
    # Se for apenas uma data, axes não será uma lista
    if n_tests == 1:
        axes = [axes]

    for i, date in enumerate(test_dates):
        print(f"Buscando dados para: {date}...")
        
        # Obtem dados pela API
        data = get_real_vs_forecast(start_date=date, days=7) # 1 dia para ver detalhe
        
        forecast = np.array(data["forecast"])
        actual = np.array(data["actual"])
        
        # Plotagem
        hours = np.arange(len(forecast))
        
        axes[i].plot(hours, forecast, 'r--', label='Previsão (Forecast API)', alpha=0.8)
        axes[i].plot(hours, actual, 'b-', label='Real (Archive API)', linewidth=2)
        
        # Calcula o erro
        rmse = np.sqrt(np.mean((forecast - actual)**2))
        
        axes[i].set_title(f"Teste de Irradiância Solar - Início: {date} (RMSE: {rmse:.2f} W)")
        axes[i].set_ylabel("Potência (W)")
        axes[i].legend()
        axes[i].grid(True, alpha=0.3)

    plt.xlabel("Horas do Dia")
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    # Pegar datas com cenários variados
    datas_para_teste = [
        #"2026-01-10", 
        #"2026-05-02",
        "2025-09-05",
        #"2025-01-02"
    ]
    
    run_solar_comparison_test(datas_para_teste)