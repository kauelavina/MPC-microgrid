import sys
from pathlib import Path

# Garante que o Python ache o módulo src (Opção 1 de caminho)
project_root = Path(__file__).resolve().parents[2]
sys.path.append(str(project_root))

# Importa as funções e a configuração que estão causando problemas
from src.api.weather_api import get_solar_actual, solar_config

def test_pipeline():
    print("=== TESTE DE PIPELINE: WEATHER_API ===\n")
    
    # PASSO 1: Checar se a configuração carregou os valores do Datasheet
    print("1. Lendo os parâmetros do Config (RealSolarConfig):")
    print(f"   Área (m²): {solar_config.area_m2}")
    print(f"   Eficiência: {solar_config.efficiency}")
    print(f"   Performance Ratio: {solar_config.performance_ratio}")
    print(f"   Azimute: {getattr(solar_config, 'azimuth', 'NÃO DEFINIDO')}")
    
    # Se qualquer um desses for 0, toda a potência será multiplicada por zero!
    if solar_config.area_m2 == 0 or solar_config.efficiency == 0:
        print("\n[ERRO] As configurações estão zeradas. Verifique o seu settings.py!")
        return

    # PASSO 2: Fazer a requisição passando pela função oficial
    start_date = "2026-04-09"
    days = 4
    print(f"\n2. Chamando a função get_solar_actual('{start_date}', days={days})...")
    
    try:
        power_values = get_solar_actual(start_date=start_date, days=days)
    except Exception as e:
        print(f"\n[ERRO] A função quebrou ao ser chamada: {e}")
        return

    # PASSO 3: Avaliar a lista gerada
    print(f"\n3. Resultados Finais (Convertidos para Potência em Watts):")
    print(f"   Tamanho da lista gerada: {len(power_values)}")
    
    if not power_values:
        print("   [ERRO] A lista retornou completamente vazia!")
        return
        
    valid_powers = [p for p in power_values if p > 0]
    print(f"   Horas com Sol (Potência > 0): {len(valid_powers)} de {len(power_values)}")
    
    if len(valid_powers) == 0:
        print("   [ERRO] A lista tem tamanho, mas todos os valores são ZERO.")
    else:
        print(f"   Pico Máximo de Potência: {max(power_values)} W")
        
        # O meio dia costuma ser perto do índice 12
        print("\n4. Amostra do dia 09/04/2026 (10h às 14h):")
        for hora in range(10, 15):
            print(f"   Hora {hora}:00 -> {power_values[hora]} W")

if __name__ == "__main__":
    test_pipeline()