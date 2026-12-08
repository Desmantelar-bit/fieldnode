"""Gera a evidência reproduzível do reliability plot S15-T7."""
from pathlib import Path

import numpy as np

from ml.calibration import reliability_points, write_reliability_svg


ROOT = Path(__file__).resolve().parents[2]


def main():
    # Fixture sintética: evidencia o protocolo, não cobertura em campo.
    residuals = np.random.default_rng(42).normal(0, 1, 400)
    points = reliability_points(residuals)
    output = ROOT / "docs" / "evidence" / "s15" / "S15-T7_reliability.svg"
    write_reliability_svg(points, output)
    print(output)


if __name__ == "__main__":
    main()
