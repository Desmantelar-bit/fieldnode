"""Reincidência, escalonamento e MTBF-lite, com evidência rastreável."""
from __future__ import annotations

from datetime import timedelta
from statistics import mean

from django.db import transaction
from django.utils import timezone

from api_tcc.models import Decision, Reincidence, Reevaluation, WorkOrder


def _rule_id(decision) -> str:
    details = decision.detalhes if isinstance(decision.detalhes, dict) else {}
    return str((details.get("regra") or {}).get("id") or (decision.event.tipo if decision.event else "REGRA_NAO_INFORMADA"))


def _policy(work_order) -> dict:
    policy = getattr(work_order.machine.organization, "policy", None)
    config = policy.reevaluation_policy if policy and isinstance(policy.reevaluation_policy, dict) else {}
    return config.get(_rule_id(work_order.decision)) or config.get("default") or {}


@transaction.atomic
def detect_reincidence(current_work_order: WorkOrder, *, detected_at=None) -> Reincidence | None:
    detected_at = detected_at or timezone.now()
    current = Reevaluation.objects.filter(work_order=current_work_order).first()
    if current is None:
        return None
    policy = _policy(current_work_order)
    window_days = policy.get("reincidence_window_days")
    if not isinstance(window_days, int) or window_days <= 0:
        return None
    rule_id = _rule_id(current_work_order.decision)
    symptom_key = str(policy.get("symptom_key") or rule_id)
    previous = WorkOrder.objects.filter(machine=current_work_order.machine, concluida_em__isnull=False, concluida_em__lt=detected_at, concluida_em__gte=detected_at - timedelta(days=window_days)).exclude(pk=current_work_order.pk).order_by("-concluida_em").first()
    if not previous:
        return None
    if _rule_id(previous.decision) != rule_id:
        return None
    previous_eval = Reevaluation.objects.filter(work_order=previous).first()
    if not previous_eval or previous_eval.resultado not in {Reevaluation.Resultado.SINTOMA_CESSOU, Reevaluation.Resultado.REINCIDENTE}:
        return None
    reincidence, _ = Reincidence.objects.get_or_create(previous_work_order=previous, current_work_order=current_work_order, symptom_key=symptom_key, defaults={"organization": current_work_order.machine.organization, "machine": current_work_order.machine, "rule_id": rule_id, "previous_decision": previous.decision, "current_decision": current_work_order.decision, "previous_resolution_at": previous.concluida_em, "detected_at": detected_at, "window_days": window_days, "evidence_references": {"previous_reevaluation_id": str(previous_eval.pk), "current_reevaluation_id": str(current.pk)}, "escalation_status": "PENDENTE", "escalation_reason": "mesmo contexto técnico retornou após resolução verificada"})
    current.resultado = Reevaluation.Resultado.REINCIDENTE
    current.resultado_telemetria = Reevaluation.Resultado.REINCIDENTE
    current.estado_consolidado = Reevaluation.Resultado.REINCIDENTE
    current.save(update_fields=["resultado", "resultado_telemetria", "estado_consolidado", "executada_em"])
    if current_work_order.prioridade != "CRITICO":
        current_work_order.prioridade = "CRITICO"
        current_work_order.save(update_fields=["prioridade"])
    return reincidence


def escalate_reincidence(reincidence: Reincidence, *, reason: str, proposed_playbook: dict | None = None) -> Reincidence:
    """Registra proposta de escalonamento; não troca playbook automaticamente."""
    reincidence.escalation_status = "REVISAR_ESPECIALISTA"
    reincidence.escalation_reason = reason
    if proposed_playbook:
        reincidence.proposed_playbook_id = str(proposed_playbook.get("id", ""))
        reincidence.proposed_playbook_version = str(proposed_playbook.get("versao", ""))
    reincidence.save(update_fields=["escalation_status", "escalation_reason", "proposed_playbook_id", "proposed_playbook_version"])
    return reincidence


def mtbf_lite(*, machine, rule_id: str, since=None, until=None) -> dict:
    qs = Decision.objects.filter(machine=machine, event__tipo=rule_id).exclude(decidido_em__isnull=True).order_by("decidido_em")
    if since:
        qs = qs.filter(decidido_em__gte=since)
    if until:
        qs = qs.filter(decidido_em__lte=until)
    moments = list(qs.values_list("decidido_em", flat=True))
    intervals = [(b - a).total_seconds() / 86400 for a, b in zip(moments, moments[1:])]
    return {"metric": "MTBF-lite", "machine_id": str(machine.pk), "rule_id": rule_id, "decision_count": len(moments), "observed_from": moments[0].isoformat() if moments else None, "observed_until": moments[-1].isoformat() if moments else None, "mean_days_between_decisions": mean(intervals) if intervals else None, "interval_count": len(intervals), "limitation": "intervalo entre decisões; não é tempo de operação nem MTBF industrial"}
