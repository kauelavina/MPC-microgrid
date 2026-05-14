import numpy as np

class WindGenerator:
    def __init__(self, rated_power=4000):
        self.rated_power = rated_power
        # Parâmetros para micro-turbina
        self.v_cut_in = 2.5   
        self.v_rated = 10.5  
        self.v_cut_out = 20.0 

    def get_power(self, wind_speed_array):
        """Converte velocidade (m/s) em potência (W)."""
        v = np.array(wind_speed_array)
        power = np.zeros_like(v)

        # Região de subida (cúbica)
        idx = (v >= self.v_cut_in) & (v < self.v_rated)
        power[idx] = self.rated_power * ((v[idx]**3 - self.v_cut_in**3) / 
                                        (self.v_rated**3 - self.v_cut_in**3))

        # Região nominal (constante)
        idx_rated = (v >= self.v_rated) & (v < self.v_cut_out)
        power[idx_rated] = self.rated_power
        
        return power