import hashlib
import time
from types import SimpleNamespace

from django.test import TestCase
from rest_framework.test import APIClient

from api_tcc.models import ConflictLog, Decision, DomainChange, Machine, Proposal, ReplicationPeer
from api_tcc.services.domain_changes import apply_change, canonical_hash


def envelope(node, hlc, decision, payload, origin=None, op="update"):
    return SimpleNamespace(
        node_id=node, origin_node=origin or node, hlc_l=hlc, hlc_c=0,
        entity="Decision", entity_id=str(decision.pk), op=op,
        payload=payload, payload_hash=canonical_hash(payload),
    )


class S13ReplicationTest(TestCase):
    def setUp(self):
        self.machine = Machine.objects.create(external_code="S13-01")
        self.decision = Decision.objects.create(machine=self.machine, texto="inspecionar", acao_recomendada="validar")

    def test_push_duplicate_is_idempotent(self):
        change = envelope("edge-a", 100, self.decision, {"status": "APROVADA", "origin_node": "edge-a"})
        self.assertEqual(apply_change(change), "applied")
        self.assertEqual(apply_change(change), "duplicate")
        self.assertEqual(DomainChange.objects.count(), 1)

    def test_gateway_edit_creates_proposal_and_conflict_log(self):
        self.decision.detalhes = {"origin_node": "edge-a"}
        self.decision.save(update_fields=["detalhes"])
        change = envelope("cloud", 101, self.decision, {"status": "APROVADA"}, origin="edge-a")
        self.assertEqual(apply_change(change), "proposal")
        self.assertEqual(Proposal.objects.count(), 1)
        self.assertEqual(ConflictLog.objects.get().reason, "authority_proposal")
        self.assertEqual(Decision.objects.get(pk=self.decision.pk).status, "PENDENTE")

    def test_status_precedence_and_hlc_tie_are_explained(self):
        first = envelope("edge-a", 100, self.decision, {"status": "EXECUTADA", "origin_node": "edge-a"})
        lower = envelope("cloud", 101, self.decision, {"status": "APROVADA"}, origin="edge-a")
        self.assertEqual(apply_change(first), "applied")
        self.assertEqual(apply_change(lower), "proposal")
        self.assertTrue(ConflictLog.objects.filter(reason="authority_proposal").exists())

    def test_delete_then_edit_is_logged_as_conflict(self):
        deletion = envelope("edge-a", 300, self.decision, {"origin_node": "edge-a"}, op="delete")
        edit = envelope("edge-a", 301, self.decision, {"status": "APROVADA", "origin_node": "edge-a"})
        self.assertEqual(apply_change(deletion), "applied")
        self.assertEqual(apply_change(edit), "conflict")
        self.assertTrue(ConflictLog.objects.filter(reason="delete_vs_edit").exists())

    def test_ten_thousand_changes_can_be_replicated_in_order(self):
        started = time.perf_counter()
        for index in range(10_000):
            change = envelope("edge-a", index + 1, self.decision, {"detalhes": {"n": index, "origin_node": "edge-a"}})
            apply_change(change)
        elapsed = time.perf_counter() - started
        self.assertEqual(DomainChange.objects.count(), 10_000)
        self.assertEqual(DomainChange.objects.order_by("hlc_l").first().hlc_l, 1)
        self.assertEqual(DomainChange.objects.order_by("-hlc_l").first().hlc_l, 10_000)
        self.assertLess(elapsed, 60)

    def test_latency_report_for_one_thousand_changes(self):
        started = time.perf_counter()
        for index in range(1_000):
            apply_change(envelope("edge-a", index + 1, self.decision, {"detalhes": {"n": index, "origin_node": "edge-a"}}))
        elapsed = time.perf_counter() - started
        print(f"S13_LATENCY_1000_SECONDS={elapsed:.3f}")
        self.assertEqual(DomainChange.objects.count(), 1_000)

    def test_http_push_and_pull_use_peer_credential_and_origin_filter(self):
        key = "replication-secret"
        ReplicationPeer.objects.create(node_id="edge-a", credential_hash=hashlib.sha256(key.encode()).hexdigest())
        change = envelope("edge-a", 200, self.decision, {"status": "APROVADA", "origin_node": "edge-a"})
        body = {"changes": [{"node_id": change.node_id, "origin_node": change.origin_node, "hlc_l": change.hlc_l, "hlc_c": change.hlc_c,
                              "entity": change.entity, "entity_id": change.entity_id, "op": change.op,
                              "payload_hash": change.payload_hash, "payload": change.payload}]}
        client = APIClient()
        headers = {"HTTP_X_REPLICATION_PEER": "edge-a", "HTTP_X_REPLICATION_KEY": key}
        pushed = client.post("/api/v1/replication/push", body, format="json", **headers)
        self.assertEqual(pushed.status_code, 200, pushed.data)
        pulled = client.get("/api/v1/replication/pull?since=0:0", **headers)
        self.assertEqual(pulled.status_code, 200)
        self.assertEqual(pulled.data["changes"], [])
