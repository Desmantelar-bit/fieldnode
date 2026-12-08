from __future__ import annotations

from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.utils import timezone

from api_tcc.models import ChecklistRun, ChecklistStepExecution, Measurement, WorkOrder
from api_tcc.services.chain import append as append_chain


def _definitions(order):
    prescription = getattr(getattr(order, "decision", None), "prescription", None)
    payload = prescription.payload if prescription else {}
    steps = payload.get("procedimento", {}).get("passos", []) if isinstance(payload, dict) else []
    return steps or (order.checklist if isinstance(order.checklist, list) else [])


@transaction.atomic
def get_or_create_run(order: WorkOrder, user, device_id=""):
    prescription = getattr(getattr(order, "decision", None), "prescription", None)
    payload = prescription.payload if prescription else {}
    playbook = payload.get("playbook", {}) if isinstance(payload, dict) else {}
    run, created = ChecklistRun.objects.get_or_create(work_order=order, defaults={"organization": order.machine.organization, "machine": order.machine, "executor": user, "prescription": prescription, "playbook_id": playbook.get("playbook_id", ""), "playbook_version": playbook.get("playbook_version", ""), "playbook_hash": playbook.get("playbook_hash", ""), "device_id": device_id})
    if created:
        for index, definition in enumerate(_definitions(order), start=1):
            step_id = definition.get("id", f"step-{index}") if isinstance(definition, dict) else f"step-{index}"
            ChecklistStepExecution.objects.create(checklist_run=run, step_id=step_id, step_order=index, definition=definition if isinstance(definition, dict) else {"descricao": str(definition)}, executor=user)
        append_chain("ChecklistRun", run.pk, {"work_order_id": str(order.pk), "playbook_hash": run.playbook_hash, "status": run.status})
    return run


def complete_step(step, data, user):
    requirements = step.definition.get("evidencias_exigidas", []) if isinstance(step.definition, dict) else []
    needs_photo = any(str(item).lower() in {"foto", "fotografia", "photo"} or (isinstance(item, dict) and item.get("tipo") in {"FOTO", "FOTOGRAFIA"}) for item in requirements)
    if needs_photo and not step.evidences.exists() and not data.get("evidence_pending"):
        raise ValueError("Este passo exige fotografia antes da conclusão.")
    for raw in data.get("measurements", []) or []:
        try:
            value = Decimal(str(raw["value"]))
        except (KeyError, InvalidOperation):
            raise ValueError("Medição inválida.") from None
        unit = str(raw.get("unit", "")).strip()
        if not unit:
            raise ValueError("Unidade da medição é obrigatória.")
        lower = Decimal(str(raw["expected_min"])) if raw.get("expected_min") is not None else None
        upper = Decimal(str(raw["expected_max"])) if raw.get("expected_max") is not None else None
        out = (lower is not None and value < lower) or (upper is not None and value > upper)
        if out and not str(raw.get("justification", "")).strip():
            raise ValueError("Medição fora da faixa exige justificativa.")
        Measurement.objects.update_or_create(local_id=str(raw.get("local_id")), defaults={"step_execution": step, "field": str(raw.get("field", "")), "value": value, "unit": unit, "measured_at": raw.get("measured_at") or timezone.now(), "measured_by": user, "expected_min": lower, "expected_max": upper, "result_status": "FORA_DA_FAIXA" if out else "DENTRO_DA_FAIXA", "justification": str(raw.get("justification", ""))})
    step.observation = str(data.get("observation", step.observation))
    step.duration_seconds = data.get("duration_seconds")
    step.status = ChecklistStepExecution.Status.CONCLUIDA
    step.completed_at = timezone.now()
    step.save(update_fields=["observation", "duration_seconds", "status", "completed_at"])
    append_chain("ChecklistStepExecution", step.pk, {"checklist_run_id": str(step.checklist_run_id), "status": step.status, "observation": step.observation, "duration_seconds": step.duration_seconds})
    return step
