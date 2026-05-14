import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
# Assumindo que suas funções estão em src/api/weather_api.py
from src.api.weather_api import get_real_vs_forecast
# from weather_api import get_real_vs_forecast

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
        
        # 1. Busca os dados usando sua lógica
        data = get_real_vs_forecast(start_date=date, days=7) # 1 dia para ver detalhe
        
        forecast = np.array(data["forecast"])
        actual = np.array(data["actual"])
        
        # 2. Plotagem
        hours = np.arange(len(forecast))
        
        axes[i].plot(hours, forecast, 'r--', label='Previsão (Forecast API)', alpha=0.8)
        axes[i].plot(hours, actual, 'b-', label='Real (Archive API)', linewidth=2)
        
        # Calcula o erro para o título
        rmse = np.sqrt(np.mean((forecast - actual)**2))
        
        axes[i].set_title(f"Teste de Irradiância Solar - Início: {date} (RMSE: {rmse:.2f} W)")
        axes[i].set_ylabel("Potência (W)")
        axes[i].legend()
        axes[i].grid(True, alpha=0.3)

    plt.xlabel("Horas do Dia")
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    # Escolha datas com comportamentos climáticos diferentes
    # Exemplo: um dia ensolarado e um dia possivelmente nublado
    datas_para_teste = [
        "2026-01-10", 
        "2026-05-02",
        "2025-09-05"
    ]
    
    run_solar_comparison_test(datas_para_teste)