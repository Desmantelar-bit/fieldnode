"""Challenger S15-T6. PyTorch/ONNX são dependências opcionais do gateway."""
from __future__ import annotations

try:
    import torch
    from torch import nn
except ImportError:  # pragma: no cover - exercised by dependency-gate tests
    torch = None
    nn = None


if nn is not None:
    class ConvAutoencoder1D(nn.Module):
        def __init__(self, n_features: int = 3):
            super().__init__()
            self.encoder = nn.Sequential(nn.Conv1d(n_features, 8, 3, padding=1), nn.ReLU(), nn.Conv1d(8, 4, 3, padding=1), nn.ReLU())
            self.decoder = nn.Sequential(nn.Conv1d(4, 8, 3, padding=1), nn.ReLU(), nn.Conv1d(8, n_features, 3, padding=1))

        def forward(self, x):
            return self.decoder(self.encoder(x))
else:
    class ConvAutoencoder1D:
        def __init__(self, *args, **kwargs):
            raise ImportError("S15-T6 exige torch; dependência opcional não instalada")


def reconstruction_score(model, batch):
    if torch is None:
        raise ImportError("S15-T6 exige torch")
    with torch.no_grad():
        return ((model(batch) - batch) ** 2).mean(dim=(1, 2))


def train_normal_only(windows, *, epochs=10, seed=42):
    if torch is None:
        raise ImportError("S15-T6 exige torch; treinamento não executado")
    torch.manual_seed(seed)
    model = ConvAutoencoder1D(windows.shape[1])
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    batch = torch.as_tensor(windows, dtype=torch.float32).transpose(1, 2)
    for _ in range(epochs):
        optimizer.zero_grad()
        loss = ((model(batch) - batch) ** 2).mean()
        loss.backward()
        optimizer.step()
    return model
