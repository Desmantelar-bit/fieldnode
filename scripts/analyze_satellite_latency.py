"""Calculate latency metrics from a real satellite campaign CSV.

Expected columns: message_id, sent_at, ack_at. Timestamps must be ISO-8601.
The script refuses an empty sample and reports the sample size, so a tiny
campaign cannot quietly masquerade as a service guarantee.
"""

import argparse
import csv
from datetime import datetime
from pathlib import Path


def percentile(values: list[float], rank: float) -> float:
    ordered = sorted(values)
    index = (len(ordered) - 1) * rank
    lower, upper = int(index), min(int(index) + 1, len(ordered) - 1)
    fraction = index - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def analyze(path: Path) -> dict[str, float | int]:
    samples = []
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if not row.get("sent_at") or not row.get("ack_at"):
                continue
            samples.append((parse_timestamp(row["ack_at"]) - parse_timestamp(row["sent_at"])).total_seconds())
    if not samples:
        raise ValueError("CSV sem amostras de latência confirmadas")
    return {"samples": len(samples), "p50_s": percentile(samples, 0.50),
            "p95_s": percentile(samples, 0.95), "min_s": min(samples), "max_s": max(samples)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    print(analyze(args.csv))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
