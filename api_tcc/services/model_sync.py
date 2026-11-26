"""Recebimento local de pacotes de modelo pela camada de replicação."""

from __future__ import annotations

import shutil
import json
from pathlib import Path

from api_tcc.ia.model_registry import ModelRegistry


def stage_model_package(source_dir: str | Path, *, registry: ModelRegistry) -> Path:
    """Copia um pacote recebido para staging; ativa sÃ³ apÃ³s validaÃ§Ã£o completa."""
    source = Path(source_dir).resolve()
    if not (source / "meta.json").is_file() or not (source / "model.bin").is_file():
        raise ValueError("pacote exige meta.json e model.bin")
    meta = json.loads((source / "meta.json").read_text(encoding="utf-8"))
    model_id = str(meta.get("model_id", "")).strip()
    if not model_id or any(char in model_id for char in "/\\"):
        raise ValueError("model_id invÃ¡lido")
    target = registry.models_dir / f"package-{model_id}"
    temporary = registry.models_dir / f".staging-{model_id}"
    if temporary.exists():
        shutil.rmtree(temporary)
    shutil.copytree(source, temporary)
    try:
        temporary.rename(target)
    except FileExistsError:
        shutil.rmtree(target)
        temporary.rename(target)
    return target
