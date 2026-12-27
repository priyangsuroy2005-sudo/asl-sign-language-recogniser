import torch
from torch import nn

DYNAMIC_MODEL_PATH = "models/dynamic.pt"


class SignLSTM(nn.Module):
    def __init__(self, input_size=63, hidden_size=64, num_classes=3):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers=2,
                            batch_first=True, dropout=0.3)
        self.fc = nn.Linear(hidden_size, num_classes)

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.fc(out[:, -1, :])


def load_dynamic_model(path=DYNAMIC_MODEL_PATH):
    checkpoint = torch.load(path, map_location="cpu")
    model = SignLSTM(num_classes=len(checkpoint["classes"]))
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return model, checkpoint["classes"]