import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

def limpar_e_ordenar_dados(df):
    """
    Função para corrigir erros lógicos do WebPlotDigitizer:
    1. Ordena os pontos pelo eixo X (cronológico) para evitar o efeito "rabisco".
    2. Remove pontos com o mesmo valor exato de X (sobrepostos).
    """
    # Ordena com base na primeira coluna (índice 0, que é o eixo X)
    df_ordenado = df.sort_values(by=0)
    
    # Remove duplicatas no eixo X para garantir que seja uma função matemática válida
    df_limpo = df_ordenado.drop_duplicates(subset=[0], keep='first')
    
    return df_limpo

def plot_csv_data(file_real, file_prev):
    print(f"Procurando os arquivos em:\n- {file_real}\n- {file_prev}")
    print("\nCarregando os dados dos arquivos CSV...")
    
    try:
        df_real = pd.read_csv(file_real, header=None, sep=';', decimal=',')
        df_pred = pd.read_csv(file_prev, header=None, sep=';', decimal=',')
    except FileNotFoundError:
        print("[ERRO] Arquivos CSV não encontrados neste caminho.")
        return
    except Exception as e:
        print(f"[ERRO] Falha ao ler os arquivos: {e}")
        return

    # === APLICA A CORREÇÃO DE ORDENAÇÃO AQUI ===
    df_real = limpar_e_ordenar_dados(df_real)
    df_pred = limpar_e_ordenar_dados(df_pred)

    # Separando os eixos após a limpeza
    x_real = df_real.iloc[:, 0].values
    y_real = df_real.iloc[:, 1].values
    
    x_pred = df_pred.iloc[:, 0].values
    y_pred = df_pred.iloc[:, 1].values

    print(f"Dados limpos e ordenados com sucesso! (Real: {len(x_real)} pontos | Prev: {len(x_pred)} pontos)")

    # --- CÁLCULO DE MÉTRICAS ---
    # Interpola a previsão para alinhar perfeitamente com os pontos X do dado Real.
    y_pred_alinhado = np.interp(x_real, x_pred, y_pred)
    
    rmse = np.sqrt(mean_squared_error(y_real, y_pred_alinhado))
    mae = mean_absolute_error(y_real, y_pred_alinhado)
    r2 = r2_score(y_real, y_pred_alinhado)
    
    potencia_pico = max(y_real)
    nrmse_percentual = (rmse / potencia_pico) * 100
    fit_percentual = 100 - nrmse_percentual
    
    print("\n--- MÉTRICAS RECALCULADAS ---")
    print(f"RMSE: {rmse:.2f} W")
    print(f"MAE:  {mae:.2f} W")
    print(f"R² (Fit): {r2:.4f} ({(r2*100):.1f}%)")
    print(f"Precisão (100% - NRMSE): {fit_percentual:.1f}%\n")

    # --- PLOTAGEM ---
    plt.figure(figsize=(14, 7))

    plt.plot(x_real, y_real, label="Real", color="black", linestyle="-", linewidth=2, zorder=10)
    plt.plot(x_pred, y_pred, label="Previsão", color="red", linestyle="--", linewidth=2, zorder=5)

    plt.title("Cenário 2: Verão", fontsize=15, fontweight='bold')
    plt.ylabel("Potência (W)", fontsize=14)
    plt.xlabel("Dias", fontsize=14)
    
    plt.xticks(range(1, 9))
    plt.xlim([min(x_real), max(x_real)])
    plt.tick_params(axis='both', labelsize=13)
    plt.grid(True, linestyle='--', alpha=0.6)
    
    texto_metricas = f"RMSE: {rmse:.2f} W\nMAE: {mae:.2f} W"
    plt.text(0.02, 0.95, texto_metricas, transform=plt.gca().transAxes, fontsize=12,
             verticalalignment='top', bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

    plt.legend(loc='upper right', fontsize=14)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    pasta_atual = os.path.dirname(os.path.abspath(__file__))
    
    # IMPORTANTE: Mude para 'real3.csv' se for esse o nome exato do arquivo que você salvou agora!
    arquivo_real = os.path.join(pasta_atual, 'real4.csv')
    arquivo_previsao = os.path.join(pasta_atual, 'previsao2.csv')
    
    plot_csv_data(arquivo_real, arquivo_previsao)