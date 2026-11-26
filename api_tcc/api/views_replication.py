"""HTTP transport for domain replication; telemetry remains on S6 endpoints."""

import gzip
import hashlib
import json
from types import SimpleNamespace

from django.http import HttpResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from api_tcc.models import DomainChange, ReplicationPeer
from api_tcc.services.domain_changes import apply_change, canonical_hash, parse_hlc
from api_tcc.services.dlq import registrar_falha_dlq


class HasReplicationCredential(BasePermission):
    def has_permission(self, request, view):
        node_id = request.headers.get("X-Replication-Peer", "")
        key = request.headers.get("X-Replication-Key", "")
        peer = ReplicationPeer.objects.filter(node_id=node_id, active=True).first()
        if not peer or not key or hashlib.sha256(key.encode()).hexdigest() != peer.credential_hash:
            return False
        request.replication_peer = peer
        return True


def _change_from_payload(item):
    required = {"node_id", "hlc_l", "hlc_c", "entity", "entity_id", "op", "payload_hash", "payload"}
    if not required.issubset(item):
        raise ValueError("DomainChange incompleto")
    if canonical_hash(item["payload"]) != item["payload_hash"]:
        raise ValueError("payload_hash inválido")
    normalized = dict(item)
    normalized.setdefault("origin_node", item["node_id"])
    return SimpleNamespace(**normalized)


@method_decorator(csrf_exempt, name="dispatch")
class ReplicationPushView(APIView):
    permission_classes = [HasReplicationCredential]

    def post(self, request):
        changes = request.data.get("changes", request.data if isinstance(request.data, list) else [])
        if not isinstance(changes, list) or len(changes) > 1000:
            return Response({"detail": "changes deve ser uma lista de até 1000 itens"}, status=status.HTTP_400_BAD_REQUEST)
        outcomes = []
        max_hlc = (0, 0)
        try:
            for item in changes:
                change = _change_from_payload(item)
                outcomes.append(apply_change(change))
                max_hlc = max(max_hlc, (change.hlc_l, change.hlc_c))
        except Exception as exc:
            registrar_falha_dlq(contexto="REPLICATION", payload_referencia={"peer": request.replication_peer.node_id}, motivo=str(exc))
            return Response({"detail": str(exc), "processed": len(outcomes)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        peer = request.replication_peer
        if max_hlc > (peer.ack_hlc_l, peer.ack_hlc_c):
            peer.ack_hlc_l, peer.ack_hlc_c = max_hlc
            peer.received_ack_hlc_l, peer.received_ack_hlc_c = max_hlc
            peer.save(update_fields=["ack_hlc_l", "ack_hlc_c", "received_ack_hlc_l", "received_ack_hlc_c", "updated_at"])
        return Response({"ack": f"{peer.ack_hlc_l}:{peer.ack_hlc_c}", "outcomes": outcomes})


class ReplicationPullView(APIView):
    permission_classes = [HasReplicationCredential]

    def get(self, request):
        try:
            since_l, since_c = parse_hlc(request.query_params.get("since"))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        peer = request.replication_peer
        changes = DomainChange.objects.exclude(origin_node=peer.node_id)
        changes = changes.filter(hlc_l__gte=since_l).exclude(hlc_l=since_l, hlc_c__lte=since_c).order_by("hlc_l", "hlc_c", "node_id")[:1000]
        body = {"changes": [
            {"node_id": c.node_id, "origin_node": c.origin_node or c.node_id, "hlc_l": c.hlc_l, "hlc_c": c.hlc_c,
             "entity": c.entity, "entity_id": c.entity_id, "op": c.op, "payload_hash": c.payload_hash, "payload": c.payload}
            for c in changes
        ]}
        raw = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
        if "gzip" in request.headers.get("Accept-Encoding", ""):
            return HttpResponse(gzip.compress(raw), content_type="application/json", headers={"Content-Encoding": "gzip"})
        return Response(body)
