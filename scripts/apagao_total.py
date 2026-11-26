"""Orquestrador seguro do protocolo S13-T8.

Ele verifica o que pode ser verificado por software e registra BLOCKED para
etapas que exigem sensor, celular, energia ou vÃ­deo. NÃ£o corta firewall nem
energia: um script que faz isso em mÃ¡quina compartilhada seria mais perigoso
que Ãºtil.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path


def check_local_api(url: str) -> tuple[str, str]:
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            return ("PASS", f"HTTP {response.status}") if response.status < 400 else ("FAIL", f"HTTP {response.status}")
    except Exception as exc:
        return "FAIL", type(exc).__name__


def run(output_dir: Path, api_url: str | None) -> dict:
    execution_id = str(uuid.uuid4())
    steps = []

    def add(step_id: str, status: str, detail: str, limitation: str | None = None):
        item = {"id": step_id, "status": status, "detail": detail}
        if limitation:
            item["limitation"] = limitation
        steps.append(item)

    add("01_wan", "BLOCKED", "isolamento WAN nÃ£o executado pelo orquestrador", "requer procedimento de bancada autorizado")
    if api_url:
        status, detail = check_local_api(api_url.rstrip("/") + "/api/health/")
        add("02_local_services", status, detail)
    else:
        add("02_local_services", "NOT_RUN", "API local nÃ£o configurada")
    add("03_telemetry_real", "BLOCKED", "aguarda confirmaÃ§Ã£o de sensor fÃ­sico", "simulador nÃ£o conta como leitura real")
    add("04_event_local", "NOT_RUN", "depende da etapa anterior")
    add("05_prescription_local", "NOT_RUN", "depende da etapa anterior")
    add("06_operator_and_work_order", "BLOCKED", "aguarda operador, celular e evidÃªncia real")
    add("07_reassessment", "NOT_RUN", "depende da execuÃ§Ã£o real")
    add("08_reboot_recovery", "BLOCKED", "nenhuma reinicializaÃ§Ã£o fÃ­sica executada")
    add("09_persistence", "NOT_RUN", "depende do ciclo completo")
    add("10_wan_restore_replication", "NOT_RUN", "depende de isolamento WAN real")
    add("11_final_integrity", "NOT_RUN", "depende das etapas anteriores")
    final = "PARTIAL" if any(item["status"] == "PASS" for item in steps) else "BLOCKED"
    report = {
        "execution_id": execution_id,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"hostname": socket.gethostname(), "pid": os.getpid(), "api_url": api_url},
        "steps": steps,
        "final_status": final,
        "limitations": ["sem hardware fÃ­sico, hotspot e vÃ­deo contÃ­nuo nesta execuÃ§Ã£o"],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / f"{execution_id}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("docs/evidence/s13/apagao_total"))
    parser.add_argument("--api-url", default=None)
    args = parser.parse_args()
    print(json.dumps(run(args.output_dir, args.api_url), ensure_ascii=False, indent=2))
