"""Benchmark reproduzível; não cria números quando um runtime não existe."""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api_tcc.copilot.llm_local import LLMError, LocalLLM


def run(prompts: list[str], provider, *, max_tokens: int, timeout: float) -> dict:
    rows, failures = [], 0
    for prompt in prompts:
        started = time.perf_counter()
        try:
            text = provider.generate(prompt, max_tokens, timeout)
            status = "success"
        except (LLMError, TimeoutError) as exc:
            text, status, failures = "", type(exc).__name__, failures + 1
        rows.append({"prompt": prompt, "status": status, "latency_ms": round((time.perf_counter() - started) * 1000, 3), "output_chars": len(text)})
    latencies = [row["latency_ms"] for row in rows if row["status"] == "success"]
    return {"evidence": "TESTADO_EM_AMBIENTE_DE_DESENVOLVIMENTO" if latencies else "NAO_EXECUTADO",
            "hardware": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
            "model": getattr(provider, "model", "unknown"), "runtime": provider.__class__.__name__,
            "count": len(rows), "success": len(latencies), "timeouts_or_errors": failures,
            "latency_median_ms": statistics.median(latencies) if latencies else None,
            "latency_p95_ms": sorted(latencies)[max(0, int(len(latencies) * .95) - 1)] if latencies else None,
            "rows": rows}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompts", default="api_tcc/copilot/eval/questions.jsonl")
    parser.add_argument("--output", default="artifacts/llm_benchmark.json")
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--max-tokens", type=int, default=128)
    args = parser.parse_args()
    prompts = [json.loads(line)["question"] for line in Path(args.prompts).read_text(encoding="utf-8").splitlines() if line.strip()]
    result = run(prompts, LocalLLM(), max_tokens=args.max_tokens, timeout=args.timeout)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("evidence", "model", "count", "success", "latency_median_ms", "latency_p95_ms")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
