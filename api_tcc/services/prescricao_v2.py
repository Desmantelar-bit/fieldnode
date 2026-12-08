"""Composição determinística do contrato prescription.v2."""
from __future__ import annotations

from datetime import datetime, timezone as dt_timezone
import uuid
from typing import Any

from django.utils import timezone
import hashlib
import json

from api_tcc.services.playbooks import hash_playbook, selecionar_playbook


COMPOSITION_VERSION = "prescription-composition-v2.1"


def _iso(value: Any) -> str | None:
    return value.isoformat() if hasattr(value, "isoformat") else value


def _hypotheses(decision) -> list[dict[str, Any]]:
    details = decision.detalhes if isinstance(decision.detalhes, dict) else {}
    values = details.get("hipoteses") or details.get("diagnostico", {}).get("hipoteses") or []
    return values if isinstance(values, list) else []


def _context_snapshot(decision) -> dict[str, Any]:
    machine = decision.machine
    spec = getattr(machine, "spec", None)
    records = list(machine.maintenance_records.order_by("-data", "-criado_em")[:20])
    return {
        "machine": {"id": str(machine.id), "external_code": machine.external_code, "organization_id": str(machine.organization_id) if machine.organization_id else None},
        "machine_spec": None if spec is None else {"modelo": spec.modelo, "ano": spec.ano, "horas_motor": str(spec.horas_motor) if spec.horas_motor is not None else None, "origem": spec.origem},
        "maintenance_history": [{"id": record.registro_id or str(record.id), "data": record.data.isoformat(), "tipo": record.tipo, "pecas": record.pecas, "origem": record.origem} for record in records],
        "stock": {"status": "NAO_DISPONIVEL", "items": None},
        "sources": ["machine", "machine_spec" if spec else "machine_spec_ausente", "maintenance_records"],
    }


def compor_prescricao_v2(decision, *, root=None, context: dict[str, Any] | None = None, now=None) -> dict[str, Any]:
    now = now or timezone.now()
    details = decision.detalhes if isinstance(decision.detalhes, dict) else {}
    event = decision.event
    rule_id = (details.get("regra") or {}).get("id") or (event.tipo if event else None) or "REGRA_NAO_INFORMADA"
    hypotheses = _hypotheses(decision)
    hypothesis_ids = [item.get("id") for item in hypotheses if isinstance(item, dict) and item.get("id")]
    playbook = selecionar_playbook(regra_id=rule_id, hipoteses=hypothesis_ids, root=root)
    snapshot = context if context is not None else _context_snapshot(decision)
    evidence = details.get("evidencias") or ([] if event is None else [{"event_id": str(event.id), "tipo": event.tipo, "severidade": event.severidade, "dados_contexto": event.dados_contexto}])
    limitations = list(details.get("limitacoes") or [])
    limitations.append("prescricao nao substitui aprovacao e execucao por profissional qualificado")
    if snapshot.get("stock", {}).get("status") != "DISPONIVEL":
        limitations.append("estoque nao integrado; disponibilidade de pecas nao foi presumida")
    status = "PRONTA_PARA_APROVACAO" if playbook else "SEM_PLAYBOOK_VALIDO"
    playbook_data = None
    steps = []
    verification = {"criterios_verificacao": [], "janela_verificacao": None, "condicoes_de_falha": [], "criterio_de_escalonamento": []}
    warnings = []
    if playbook:
        playbook_data = {"playbook_id": playbook["id"], "playbook_version": playbook["versao"], "playbook_hash": hash_playbook(playbook), "playbook_status": playbook["status"], "reviewed_by": playbook["governanca"].get("revisado_por"), "reviewed_at": playbook["governanca"].get("data_revisao")}
        steps = [{"id": step["id"], "ordem": step["ordem"], "descricao": step["descricao"], "ferramentas": step.get("ferramentas", []), "pecas": step.get("pecas", []), "evidencias_exigidas": step["evidencias_exigidas"], "restricoes": playbook["seguranca"].get("restricoes", []), "avisos_de_seguranca": playbook["seguranca"].get("avisos", [])} for step in playbook["passos"]]
        verification = {"criterios_verificacao": playbook["verificacao"]["criterios_verificacao"], "janela_verificacao": playbook["verificacao"].get("janela_verificacao_min"), "condicoes_de_falha": playbook["verificacao"].get("condicoes_de_falha", []), "criterio_de_escalonamento": playbook["verificacao"].get("escalar_se", [])}
    else:
        warnings.append("nenhum playbook vigente, válido e compatível foi encontrado")
    seed = f"{decision.pk}:{COMPOSITION_VERSION}:{playbook_data['playbook_hash'] if playbook_data else 'none'}"
    prescription_id = str(uuid.uuid5(uuid.NAMESPACE_URL, seed))
    severity = decision.severidade
    return {
        "schema_version": "prescription.v2",
        "prescription_id": prescription_id,
        "decision_id": str(decision.pk),
        "machine_id": str(decision.machine_id),
        "organization_id": str(decision.machine.organization_id) if decision.machine.organization_id else None,
        "created_at": _iso(now),
        "status": status,
        "observado": details.get("observado") or decision.texto,
        "regra_id": rule_id,
        "severidade": severity,
        "evidencias": evidence,
        "origem_dos_dados": details.get("origem_dos_dados") or "Decision.detalhes",
        "diagnostico": {"hipoteses": hypotheses, "nivel_de_confianca": None, "dados_faltantes": details.get("dados_faltantes", []), "justificativas": details.get("justificativas", []), "limitacoes": limitations},
        "playbook": playbook_data,
        "procedimento": {"passos": steps, "ordem": [step["id"] for step in steps], "ferramentas": sorted({tool for step in steps for tool in step["ferramentas"]}), "pecas": sorted({part for step in steps for part in step["pecas"]})},
        "planejamento": {"tempo_estimado_min": playbook.get("tempo_estimado_min") if playbook else None, "tempo_origem": "PLAYBOOK" if playbook and playbook.get("tempo_estimado_min") is not None else "NAO_INFORMADO", "urgencia": severity, "justificativa_urgencia": f"severidade observada na Decision: {severity}", "responsavel_sugerido": None, "prazo_sugerido": None},
        "verificacao": verification,
        "proveniencia": {"composition_version": COMPOSITION_VERSION, "context_snapshot": snapshot, "generated_at": _iso(now), "source_references": [f"decision:{decision.pk}"] + ([f"playbook:{playbook['id']}@{playbook['versao']}"] if playbook else []), "warnings": warnings, "limitations": limitations},
    }


def persistir_prescricao_v2(decision, *, root=None, context=None, now=None):
    """Persiste uma única composição; o payload salvo é o registro histórico."""
    from api_tcc.models import Prescription

    payload = compor_prescricao_v2(decision, root=root, context=context, now=now)
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(encoded).hexdigest()
    existing = Prescription.objects.filter(decision=decision).first()
    if existing:
        if existing.payload_hash != digest:
            raise ValueError("Decision já possui uma prescrição histórica diferente; não sobrescreva o snapshot")
        return existing
    return Prescription.objects.create(
        decision=decision,
        machine=decision.machine,
        organization=decision.machine.organization,
        schema_version=payload["schema_version"],
        status=payload["status"],
        payload=payload,
        payload_hash=digest,
        composition_version=payload["proveniencia"]["composition_version"],
    )
