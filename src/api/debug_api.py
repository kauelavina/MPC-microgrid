import requests

def run_api_diagnostic():
    url = "https://api.open-meteo.com/v1/forecast"
    
    params = {
        "latitude": -27.5967,
        "longitude": -48.5492,
        "start_date": "2026-04-09",
        "end_date": "2026-04-10", # Teste curto de 2 dias
        "hourly": "shortwave_radiation,global_tilted_irradiance",
        "timezone": "America/Sao_Paulo",
        "tilt": 25,
        "azimuth": 180
    }

    print("=== DIAGNÓSTICO DA API OPEN-METEO ===\n")
    
    # 1. Monta a URL para você clicar e ver no navegador
    req = requests.Request('GET', url, params=params).prepare()
    print(f"CLIQUE AQUI PARA VER O JSON NO NAVEGADOR:\n{req.url}\n")
    
    try:
        response = requests.Session().send(req, timeout=15)
        print(f"Status HTTP: {response.status_code}")
        
        if response.status_code != 200:
            print("Erro retornado pela API:", response.text)
            return
            
        data = response.json()
        hourly = data.get("hourly", {})
        
        # 2. Verifica a Radiação Global (O Sol em si)
        sw = hourly.get("shortwave_radiation", [])
        sw_valid = [x for x in sw if x is not None and x > 0]
        print(f"\n[Radiação Global Horizontal]")
        print(f"Pontos maiores que zero: {len(sw_valid)} de {len(sw)}")
        print(f"Pico Máximo: {max(sw_valid) if sw_valid else 0} W/m²")

        # 3. Verifica a Radiação Inclinada (A placa solar)
        tilted = hourly.get("global_tilted_irradiance", [])
        tilted_valid = [x for x in tilted if x is not None and x > 0]
        print(f"\n[Radiação Inclinada na Placa]")
        print(f"Pontos maiores que zero: {len(tilted_valid)} de {len(tilted)}")
        print(f"Pico Máximo: {max(tilted_valid) if tilted_valid else 0} W/m²")
        
        # 4. Mostra uma amostra do meio-dia (onde deveria ter sol máximo)
        print("\n[Amostra de Dados - Meio Dia (12:00)]")
        times = hourly.get("time", [])
        for i, t in enumerate(times):
            if "12:00" in t:
                print(f"Data/Hora: {t} | Global: {sw[i]} W/m² | Inclinada: {tilted[i]} W/m²")
                
    except Exception as e:
        print(f"Falha de conexão: {e}")

if __name__ == "__main__":
    run_api_diagnostic()