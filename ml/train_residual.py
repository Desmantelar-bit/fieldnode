"""Treina o modelo de resíduo térmico a partir de JSONL versionado."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ml.models.residual import ResidualModel


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="JSONL com uma observação por linha")
    parser.add_argument("--component", required=True)
    parser.add_argument("--train-session", action="append", dest="train_sessions")
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--metadata-output", type=Path)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
    model = ResidualModel.fit(rows, component=args.component, train_sessions=set(args.train_sessions) if args.train_sessions else None)
    result = {"metadata": model.metadata()}
    if args.calibration:
        calibration_rows = [json.loads(line) for line in args.calibration.read_text(encoding="utf-8").splitlines() if line.strip()]
        result["calibration"] = model.calibrate(calibration_rows)
        result["metadata"] = model.metadata()
    payload = json.dumps(result, indent=2, ensure_ascii=False)
    if args.metadata_output:
        args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
        args.metadata_output.write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
