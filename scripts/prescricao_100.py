"""Pré-aceite honesto do ciclo PRESCRIÇÃO-100.

O comando audita contratos e pré-condições sem fabricar evidência operacional.
Sem playbook vigente, operador, gateway ou nuvem, ele grava ``BLOCKED``.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "docs" / "evidence" / "s16"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def classify_environment(*, gateway_marker: str | None = None, physical_sensor: bool = False) -> str:
    """Classifica evidência observável, nunca um argumento livre."""
    if physical_sensor and gateway_marker:
        return "GATEWAY_REAL"
    return "SOFTWARE_SIMULADO"


def preflight(*, run_id: str, environment: str) -> dict:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "setup.settings")
    import django
    django.setup()
    from api_tcc.models import AuditChain, DomainChange, Machine, Prescription, WorkOrder
    from api_tcc.services.playbooks import carregar_playbooks, selecionar_playbook

    playbooks = carregar_playbooks(ROOT / "playbooks")
    current = [item for item in playbooks if item.get("status") == "vigente"]
    blockers = []
    if not current:
        blockers.append("nenhum playbook vigente, revisado e válido disponível")
    if not Machine.objects.filter(is_demo=True).exists():
        blockers.append("nenhuma máquina explicitamente marcada como demo para o runner")
    if environment == "SOFTWARE_SIMULADO":
        blockers.append("aceite operacional pendente: ambiente não é gateway/bancada/campo real")
    blockers.append("operador independente, vídeo contínuo e mecânico parceiro precisam ser registrados fora do código")
    blockers.append("replicação em nuvem e ausência de duplicata precisam de destino verificável")
    contracts = {
        "playbooks_total": len(playbooks),
        "playbooks_vigentes": len(current),
        "models_available": all(model is not None for model in (AuditChain, DomainChange, Machine, Prescription, WorkOrder)),
        "selection_contract": selecionar_playbook(regra_id="__PRESCRICAO_100_PREFLIGHT__", root=ROOT / "playbooks") is None,
    }
    assert contracts["models_available"]
    assert contracts["selection_contract"]
    return {
        "run_id": run_id,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "environment": environment,
        "classification": "ACEITE_SOFTWARE" if environment == "SOFTWARE_SIMULADO" else "ACEITE_OPERACIONAL_PENDENTE",
        "contracts": contracts,
        "steps": [
            {"name": "preflight", "status": "PASS" if not blockers else "BLOCKED", "details": "contratos carregados; sem mutação"},
            {"name": "ciclo_integrado", "status": "NOT_RUN", "details": "requer dependências externas e playbook vigente"},
        ],
        "blockers": blockers,
        "result": "BLOCKED" if blockers else "READY_FOR_OPERATOR",
    }


def write_report(report: dict) -> Path:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    destination = REPORT_DIR / f"prescricao-100-{report['run_id']}.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pré-aceite do ciclo PRESCRIÇÃO-100")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = preflight(run_id=args.run_id or str(uuid.uuid4()), environment=classify_environment())
    path = write_report(report)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"{report['result']}: {path}")
        for blocker in report["blockers"]:
            print(f"- {blocker}")
    return 0 if report["result"] == "READY_FOR_OPERATOR" else 2


if __name__ == "__main__":
    raise SystemExit(main())
