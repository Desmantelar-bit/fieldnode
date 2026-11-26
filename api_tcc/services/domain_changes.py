"""Registro, aplicação e reconciliação do domínio replicável."""

from __future__ import annotations

import hashlib
import json

from django.db import IntegrityError, transaction

from api_tcc.models import ConflictLog, Decision, DomainChange, Proposal, WorkOrder
from api_tcc.services.hlc import clock


def canonical_hash(payload: object) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def record_domain_change(*, entity: str, entity_id: object, op: str, payload: dict) -> DomainChange:
    hlc_l, hlc_c, node_id = clock().now()
    return DomainChange.objects.create(
        node_id=node_id, origin_node=payload.get("origin_node", node_id), hlc_l=hlc_l, hlc_c=hlc_c,
        entity=entity, entity_id=str(entity_id), op=op, payload_hash=canonical_hash(payload), payload=payload,
    )


def resolve(entity: str, entity_id: str):
    model = {"Decision": Decision, "WorkOrder": WorkOrder}.get(entity)
    if model is None:
        raise ValueError(f"entidade não replicável: {entity}")
    return model.objects.select_for_update().get(pk=entity_id)


def _snapshot(entity) -> dict:
    details = getattr(entity, "detalhes", None)
    if details is None:
        history = getattr(entity, "historico", []) or []
        details = history[-1] if history and isinstance(history[-1], dict) else {}
    return {"id": str(entity.pk), "status": getattr(entity, "status", None), "detalhes": details or {}}


def _version(change):
    return change.hlc_l, change.hlc_c, change.node_id


def _conflict(entity, change, winner, reason):
    return ConflictLog.objects.create(
        entity=change.entity, entity_id=change.entity_id, local_version=_snapshot(entity),
        incoming_version={**change.payload, "hlc_l": change.hlc_l, "hlc_c": change.hlc_c, "node_id": change.node_id},
        winner=winner, reason=reason,
    )


def merge(entity, change):
    """Aplica autoridade, precedência de status e desempate determinístico."""
    payload = change.payload or {}
    current_origin = (_snapshot(entity)["detalhes"] or {}).get("origin_node")
    origin = payload.get("origin_node") or change.origin_node or change.node_id
    if current_origin and current_origin != change.node_id:
        Proposal.objects.get_or_create(
            entity=change.entity, entity_id=change.entity_id, change_hlc_l=change.hlc_l, change_hlc_c=change.hlc_c,
            defaults={"source_node": change.node_id, "payload": payload},
        )
        _conflict(entity, change, "local", "authority_proposal")
        return "proposal"

    current = getattr(entity, "status", None)
    incoming = payload.get("status")
    rank = {"PENDENTE": 1, "ADIADA": 2, "APROVADA": 3, "EM_EXECUCAO": 4, "EXECUTADA": 5}
    if current in rank and incoming in rank and rank[incoming] < rank[current]:
        _conflict(entity, change, "local", "status_precedence")
        return "conflict"
    details = dict(getattr(entity, "detalhes", {}) or {})
    current_version = (
        details.get("last_hlc_l", 0), details.get("last_hlc_c", 0), details.get("last_node", "")
    )
    if current_version and incoming == current and _version(change) <= current_version:
        _conflict(entity, change, "local", "hlc_tie_break")
        return "conflict"
    if incoming in {"REJEITADA", "CANCELADA"} and payload.get("actor_role") not in {"admin", "supervisor", "operator_authorized"}:
        _conflict(entity, change, "local", "protected_terminal_status")
        return "conflict"

    if change.op == "delete":
        entity.delete()
        return "applied"
    allowed = {field.name for field in entity._meta.fields if field.name not in {"id", "criado_em", "updated_at"}}
    changed = [key for key in payload if key in allowed]
    for key in changed:
        setattr(entity, key, payload[key])
    if hasattr(entity, "detalhes"):
        details.setdefault("origin_node", origin)
        details.update({"last_hlc_l": change.hlc_l, "last_hlc_c": change.hlc_c, "last_node": change.node_id})
        entity.detalhes = details
        if "detalhes" not in changed:
            changed.append("detalhes")
    elif hasattr(entity, "historico"):
        history = list(entity.historico or [])
        history.append({"origin_node": origin, "last_hlc_l": change.hlc_l, "last_hlc_c": change.hlc_c, "last_node": change.node_id})
        entity.historico = history[-100:]
        changed.append("historico")
    entity.save(update_fields=changed or None)
    return "applied"


def apply_change(change):
    """Aplica o envelope de forma idempotente e registra-o atomicamente."""
    # Receber um HLC remoto tambem avanca o relogio local. Assim, uma mudanca
    # criada depois da reconciliacao nao pode nascer antes da referencia
    # remota que ja foi persistida neste no.
    clock().update((change.hlc_l, change.hlc_c, change.node_id))
    existing = DomainChange.objects.filter(node_id=change.node_id, hlc_l=change.hlc_l, hlc_c=change.hlc_c).first()
    if existing:
        if existing.payload_hash != change.payload_hash:
            raise ValueError("mesma identidade HLC com payload_hash divergente")
        return "duplicate"
    if canonical_hash(change.payload) != change.payload_hash:
        raise ValueError("payload_hash inválido")
    try:
        with transaction.atomic():
            try:
                entity = resolve(change.entity, change.entity_id)
            except (Decision.DoesNotExist, WorkOrder.DoesNotExist):
                if change.op == "delete":
                    outcome = "duplicate"
                else:
                    ConflictLog.objects.create(
                        entity=change.entity, entity_id=change.entity_id, local_version={"deleted": True},
                        incoming_version={**change.payload, "hlc_l": change.hlc_l, "hlc_c": change.hlc_c, "node_id": change.node_id},
                        winner="local", reason="delete_vs_edit",
                    )
                    outcome = "conflict"
            else:
                outcome = merge(entity, change)
            DomainChange.objects.create(
                node_id=change.node_id, origin_node=change.origin_node or change.node_id,
                hlc_l=change.hlc_l, hlc_c=change.hlc_c, entity=change.entity, entity_id=change.entity_id,
                op=change.op, payload_hash=change.payload_hash, payload=change.payload,
            )
        return outcome
    except IntegrityError:
        return "duplicate"


def parse_hlc(value: str | None) -> tuple[int, int]:
    if not value:
        return 0, 0
    try:
        left, right = value.split(":", 1)
        return int(left), int(right)
    except (TypeError, ValueError) as exc:
        raise ValueError("since deve ser HLC no formato l:c") from exc
