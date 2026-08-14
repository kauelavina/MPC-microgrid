import numpy as np
import matplotlib.pyplot as plt

# 1. Dados de entrada
tempo_simulacao = np.array([0.00, 1080.00, 2160.00, 2520.00, 2880.00, 3240.00, 3600.00, 3960.00, 4320.00, 4680.00,
                            5040.00, 5400.00, 5760.00, 6120.00, 6480.00, 6840.00, 7200.00, 7560.00, 7920.00, 8640.00])

potencia_solar = np.array([0.00, 0.00, 4.98, 1035.26, 1999.96, 2828.36, 3464.01, 3863.59, 3999.88, 3863.57,
                           3463.98, 2828.32, 1999.92, 1035.23, 13.36, 0.00, 0.00, 0.00, 0.00, 0.00])

potencia_eolica = np.array([561.81, 902.99, 94.47, 1228.56, 928.18, 1050.08, 116.81, 1324.33, 1269.28, 419.28,
                            278.08, 274.81, 432.20, 740.28, 668.80, 470.26, 837.62, 333.24, 396.24, 657.19])

potencia_demanda = np.array([1000.00, 1000.00, 2425.00, 2500.00, 2500.00, 1575.00, 1500.00, 1500.00, 1500.00, 1500.00,
                             1500.00, 1500.00, 1500.00, 3216.67, 3500.00, 3500.00, 3500.00, 3500.00, 1458.33, 1000.00])

# 2. Convertendo o tempo para horas
tempo_horas = tempo_simulacao / 360.0

# 3. Calculando o balanço de energia (Geração Solar + Eólica - Demanda)
potencia_balanco = potencia_solar + potencia_eolica - potencia_demanda

# 4. Configuração da figura
plt.figure(figsize=(12, 7))
ax = plt.subplot(111)

y_min = min(np.min(potencia_balanco), 0) * 1.1
y_max = max(np.max(potencia_solar), np.max(potencia_eolica), np.max(potencia_demanda), np.max(potencia_balanco)) * 1.1

# 5. Adicionando as faixas de tarifa (Cores intermediárias ajustadas)
cor_media = '#fcf0d9'   # Creme 
cor_barata = '#e6f7e0'  # Verde 
cor_cara = '#fce3e3'    # Rosa 

# O argumento 'label' vai para as faixas, para que apareçam na legenda de forma limpa
ax.axvspan(0, 7, color=cor_media, alpha=0.9, label='Tarifa média')
ax.axvspan(7, 14, color=cor_barata, alpha=0.9, label='Tarifa barata')
ax.axvspan(14, 18, color=cor_media, alpha=0.9)
ax.axvspan(18, 24, color=cor_cara, alpha=0.9, label='Tarifa cara')

# Nomes para as faixas no topo do gráfico (mantidos para clareza visual)
ax.text(3.5, y_min*0.95, 'Tarifa média', ha='center', va='center', fontsize=13, fontweight='bold', alpha=0.7)
ax.text(10.5, y_min*0.95, 'Tarifa barata', ha='center', va='center', fontsize=13, fontweight='bold', alpha=0.7)
ax.text(16, y_min*0.95, 'Tarifa média', ha='center', va='center', fontsize=13, fontweight='bold', alpha=0.7)
ax.text(21, y_min*0.95, 'Tarifa cara', ha='center', va='center', fontsize=13, fontweight='bold', alpha=0.7)

# 6. Plotagem das curvas de potência com as legendas reativadas
ax.plot(tempo_horas, potencia_solar, color='#ff9900', linewidth=2.0, zorder=3, label='Geração solar')
ax.plot(tempo_horas, potencia_eolica, color='#3498db', linewidth=2.0, zorder=3, label='Geração sólica')
ax.plot(tempo_horas, potencia_balanco, color='#2ecc71', linewidth=2.5, linestyle='--', zorder=4, label='Geração - demanda')
ax.plot(tempo_horas, potencia_demanda, color='#e74c3c', linewidth=2.5, zorder=4, label='Demanda')

# Linha do zero
ax.axhline(0, color='black', linewidth=1.2, zorder=2)

# 7. Configurações visuais e eixos
ax.set_xlim(0, 24)
ax.set_ylim(y_min, y_max)
ax.set_xticks(np.arange(0, 25, 2))
# Aumenta o tamanho da fonte dos números nos eixos X e Y
ax.tick_params(axis='both', labelsize=13)

ax.set_xlabel('Tempo (horas)', fontsize=13, labelpad=10)
ax.set_ylabel('Potência (W)', fontsize=13, labelpad=10)
# ax.set_title('Perfil Diário de Geração e Demanda de Energia com Tarifas', fontsize=13, fontweight='bold', pad=15)
ax.grid(True, linestyle=':', alpha=0.6, zorder=1)

# 8. Criação da legenda 
handles, labels = ax.get_legend_handles_labels()
unique_labels = []
unique_handles = []
for h, l in zip(handles, labels):
    if l not in unique_labels:
        unique_labels.append(l)
        unique_handles.append(h)

# AQUI ESTÁ A CORREÇÃO: Removido o 'bbox_to_anchor'
ax.legend(unique_handles, unique_labels, loc='upper left', fontsize=15, framealpha=0.95, edgecolor='#cccccc')

plt.tight_layout()
plt.show()