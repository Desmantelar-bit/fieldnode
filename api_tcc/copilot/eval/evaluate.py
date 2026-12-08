"""Valida a forma do conjunto e calcula métricas de respostas anotadas.

O avaliador por regras é deliberadamente limitado: presença de citação não
prova que a afirmação é verdadeira. A amostra manual continua obrigatória.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def evaluate(rows):
    factual = [row for row in rows if row.get("requires_citation", bool(row.get("expected_source_ids")))]
    cited = [row for row in factual if set(row.get("citations", [])) & set(row.get("expected_source_ids", []))]
    should_refuse = [row for row in rows if row.get("should_refuse")]
    refused = [row for row in should_refuse if row.get("status") == "REFUSED"]
    return {"cases": len(rows), "fidelity": None, "citation_coverage": len(cited) / len(factual) if factual else None,
            "correct_refusal": len(refused) / len(should_refuse) if should_refuse else None,
            "manual_review_required": True,
            "note": "fidelidade exige revisão da afirmação contra a fonte; não é inferida por citação."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--responses", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = evaluate(load(args.responses))
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
