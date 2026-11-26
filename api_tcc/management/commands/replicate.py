"""Bidirectional domain replication worker with bounded exponential backoff."""

import time
import os

import requests
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q

from api_tcc.models import DomainChange, ReplicationPeer
from api_tcc.services.dlq import registrar_falha_dlq
from api_tcc.services.domain_changes import apply_change


class Command(BaseCommand):
    help = "Replica DomainChange entre este nó e um peer cadastrado."

    def add_arguments(self, parser):
        parser.add_argument("peer")
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--max-attempts", type=int, default=5)

    def handle(self, *args, **options):
        peer = ReplicationPeer.objects.get(node_id=options["peer"], active=True)
        if not peer.endpoint_url:
            raise CommandError("peer sem endpoint_url")
        key = os.environ.get("FIELDNODE_REPLICATION_KEY", "")
        if not key:
            raise CommandError("FIELDNODE_REPLICATION_KEY não configurada")
        headers = {"X-Replication-Peer": peer.node_id, "X-Replication-Key": key}
        self._run(peer, headers, options["max_attempts"])

    def _request(self, method, url, max_attempts=5, **kwargs):
        last = None
        for attempt in range(max_attempts):
            try:
                response = requests.request(method, url, timeout=15, **kwargs)
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                last = exc
                if attempt < max_attempts - 1:
                    time.sleep(2 ** attempt)
        raise last

    def _run(self, peer, headers, max_attempts):
        since = f"{peer.received_ack_hlc_l}:{peer.received_ack_hlc_c}"
        try:
            pulled = self._request("GET", f"{peer.endpoint_url.rstrip('/')}/api/v1/replication/pull", max_attempts=max_attempts, params={"since": since}, headers=headers).json()
            for item in pulled.get("changes", []):
                apply_change(type("IncomingChange", (), item)())
            if pulled.get("changes"):
                last = pulled["changes"][-1]
                peer.received_ack_hlc_l, peer.received_ack_hlc_c = last["hlc_l"], last["hlc_c"]
            batch = list(DomainChange.objects.exclude(origin_node=peer.node_id).filter(
                Q(hlc_l__gt=peer.sent_ack_hlc_l) | Q(hlc_l=peer.sent_ack_hlc_l, hlc_c__gt=peer.sent_ack_hlc_c)
            ).order_by("hlc_l", "hlc_c", "node_id")[:1000])
            payload = {"changes": [
                {"node_id": c.node_id, "origin_node": c.origin_node or c.node_id, "hlc_l": c.hlc_l, "hlc_c": c.hlc_c, "entity": c.entity,
                 "entity_id": c.entity_id, "op": c.op, "payload_hash": c.payload_hash, "payload": c.payload}
                for c in batch
            ]}
            if batch:
                ack = self._request("POST", f"{peer.endpoint_url.rstrip('/')}/api/v1/replication/push", max_attempts=max_attempts, json=payload, headers=headers).json().get("ack", since)
                peer.sent_ack_hlc_l, peer.sent_ack_hlc_c = map(int, ack.split(":", 1))
                peer.ack_hlc_l, peer.ack_hlc_c = peer.sent_ack_hlc_l, peer.sent_ack_hlc_c
            peer.save(update_fields=["ack_hlc_l", "ack_hlc_c", "received_ack_hlc_l", "received_ack_hlc_c", "sent_ack_hlc_l", "sent_ack_hlc_c", "updated_at"])
            self.stdout.write(self.style.SUCCESS(f"peer={peer.node_id} pulled={len(pulled.get('changes', []))} pushed={len(batch)} ack={peer.ack_hlc_l}:{peer.ack_hlc_c}"))
        except Exception as exc:
            registrar_falha_dlq(contexto="REPLICATION", payload_referencia={"peer": peer.node_id}, motivo=str(exc))
            raise CommandError(f"replicação falhou: {exc}")
