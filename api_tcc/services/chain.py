"""Escrita, verificacao e ancoragem da cadeia de auditoria."""

from __future__ import annotations

import hashlib
import json

from django.conf import settings
from django.db import transaction

from api_tcc.models import AuditChain, AuditChainAnchor
from api_tcc.services.hlc import clock

GENESIS = "GENESIS"


def canonical_bytes(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode()


@transaction.atomic
def append(entity, entity_id, payload: dict, hlc=None) -> AuditChain:
    previous = AuditChain.objects.select_for_update().order_by("-seq").first()
    if hlc is None:
        hlc_l, hlc_c, node_id = clock().now()
    else:
        hlc_l, hlc_c = int(hlc[0]), int(hlc[1])
        node_id = str(hlc[2]) if len(hlc) > 2 else getattr(settings, "NODE_ID", "") or "cloud"
    body = canonical_bytes(payload)
    payload_hash = hashlib.sha256(body).hexdigest()
    prev_hash = previous.hash if previous else GENESIS
    digest = hashlib.sha256((prev_hash + body.decode()).encode()).hexdigest()
    return AuditChain.objects.create(seq=(previous.seq + 1 if previous else 1), entity=str(entity), entity_id=str(entity_id), payload=payload, payload_hash=payload_hash, prev_hash=prev_hash, hash=digest, hlc_l=hlc_l, hlc_c=hlc_c, node_id=node_id)


def verify_chain() -> dict:
    previous_hash = GENESIS
    for entry in AuditChain.objects.order_by("seq"):
        body = canonical_bytes(entry.payload)
        expected_payload = hashlib.sha256(body).hexdigest()
        expected_hash = hashlib.sha256((previous_hash + body.decode()).encode()).hexdigest()
        if entry.prev_hash != previous_hash or entry.payload_hash != expected_payload or entry.hash != expected_hash:
            return {"valid": False, "first_broken_seq": entry.seq, "expected_prev_hash": previous_hash, "stored_hash": entry.hash}
        previous_hash = entry.hash
    return {"valid": True, "entries": AuditChain.objects.count(), "last_seq": AuditChain.objects.order_by("-seq").values_list("seq", flat=True).first(), "last_hash": previous_hash}


@transaction.atomic
def create_anchor(*, external_reference="") -> AuditChainAnchor:
    latest = AuditChain.objects.order_by("-seq").first()
    if latest is None:
        raise ValueError("nao ha fatos para ancorar")
    return AuditChainAnchor.objects.create(node_id=latest.node_id, seq=latest.seq, chain_hash=latest.hash, external_reference=external_reference)


def verify_anchor(anchor: AuditChainAnchor) -> bool:
    entry = AuditChain.objects.filter(seq=anchor.seq, node_id=anchor.node_id).first()
    return entry is not None and entry.hash == anchor.chain_hash
