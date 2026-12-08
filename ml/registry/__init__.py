"""Registro versionado e auditável de modelos."""

from .lifecycle import (
    GateResult,
    LifecycleRegistry,
    ModelState,
    ModelVersion,
    PromotionStatus,
    ShadowResult,
    pode_promover,
)

__all__ = [
    "GateResult", "LifecycleRegistry", "ModelState", "ModelVersion",
    "PromotionStatus", "ShadowResult", "pode_promover",
]
