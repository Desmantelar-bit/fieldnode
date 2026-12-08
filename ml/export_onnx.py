"""Exportação explícita do challenger; não instala dependências silenciosamente."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ml.models.autoencoder import ConvAutoencoder1D, train_normal_only, torch


def export_normal_autoencoder(windows: np.ndarray, output: Path, *, epochs=10, seed=42) -> dict:
    if torch is None:
        raise RuntimeError("ONNX bloqueado: torch não está instalado")
    model = train_normal_only(windows, epochs=epochs, seed=seed).eval()
    output.parent.mkdir(parents=True, exist_ok=True)
    example = torch.as_tensor(windows[:1], dtype=torch.float32).transpose(1, 2)
    torch.onnx.export(model, example, output, input_names=["window"], output_names=["reconstruction"], dynamo=False)
    return {"path": str(output), "input_shape": list(example.shape), "seed": seed, "normal_only": True}
