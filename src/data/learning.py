# Sugestão de novo arquivo: src/learning/forecaster.py
import torch
import torch.nn as nn

class DemandForecaster(nn.Module):
    def __init__(self, input_size, hidden_size, output_size):
        super(DemandForecaster, self).__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, batch_first=True)
        self.linear = nn.Linear(hidden_size, output_size)
        
    def forward(self, x):
        # x: sequência histórica de p_net
        out, _ = self.lstm(x)
        return self.linear(out[:, -1, :]) # Retorna o horizonte N