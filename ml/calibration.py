"""Calibração conformal split para limites de resíduos."""
from __future__ import annotations

from pathlib import Path

import numpy as np


def conformal_threshold(resid_val: np.ndarray, alpha: float = 0.05) -> float:
    """Quantil finito-sample de ``|resid_val|`` para split conformal.

    A cobertura marginal nominal depende de trocabilidade entre calibração e
    uso futuro. Deriva, mudança de regime e dependência temporal podem quebrá-la.
    """
    residuals = np.asarray(resid_val, dtype=float).reshape(-1)
    if residuals.size == 0:
        raise ValueError("resid_val não pode ser vazio")
    if not 0 < alpha < 1:
        raise ValueError("alpha deve estar entre 0 e 1")
    if not np.isfinite(residuals).all():
        raise ValueError("resid_val contém valores não finitos")
    n = len(residuals)
    q = np.ceil((n + 1) * (1 - alpha)) / n
    return float(np.quantile(np.abs(residuals), min(q, 1.0), method="higher"))


def empirical_coverage(residuals: np.ndarray, threshold: float) -> float:
    values = np.asarray(residuals, dtype=float).reshape(-1)
    if values.size == 0 or threshold < 0 or not np.isfinite(threshold):
        raise ValueError("residuals deve ser não vazio e threshold finito não negativo")
    return float(np.mean(np.abs(values) <= threshold))


def reliability_points(residuals: np.ndarray, alphas=(0.01, 0.05, 0.10, 0.20)) -> list[dict[str, float]]:
    values = np.asarray(residuals, dtype=float)
    return [{"nominal": 1 - alpha, "observed": empirical_coverage(values, conformal_threshold(values, alpha))} for alpha in alphas]


def write_reliability_svg(points: list[dict[str, float]], output: str | Path) -> Path:
    """Publica um gráfico SVG sem exigir matplotlib no gateway."""
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    width, height, pad = 640, 420, 56

    def xy(value):
        return pad + value * (width - 2 * pad), height - pad - value * (height - 2 * pad)

    dots = ''.join(f'<circle cx="{xy(p["nominal"])[0]:.2f}" cy="{xy(p["observed"])[1]:.2f}" r="5" fill="#c27832"/>' for p in points)
    start, end = xy(0), xy(1)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="100%" height="100%" fill="#fbfaf6"/>
<text x="320" y="28" text-anchor="middle" font-family="sans-serif" font-size="18" font-weight="700">Conformal reliability</text>
<line x1="{start[0]}" y1="{start[1]}" x2="{end[0]}" y2="{end[1]}" stroke="#a8b7ad" stroke-dasharray="5 5"/>
<line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#39463f"/><line x1="{pad}" y1="{height-pad}" x2="{pad}" y2="{pad}" stroke="#39463f"/>
{dots}<text x="320" y="416" text-anchor="middle" font-family="sans-serif" font-size="12">Cobertura nominal</text>
<text x="16" y="210" text-anchor="middle" transform="rotate(-90 16 210)" font-family="sans-serif" font-size="12">Cobertura observada</text></svg>'''
    destination.write_text(svg, encoding="utf-8")
    return destination
