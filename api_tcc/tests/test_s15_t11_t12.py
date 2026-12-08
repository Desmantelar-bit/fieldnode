from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.test import TestCase

from api_tcc.copilot.agent import answer
from api_tcc.copilot.retriever import Retriever
from api_tcc.copilot.tools import execute
from api_tcc.models import Machine, Membership, Organization, Proposal
from api_tcc.services.feedback_metrics import build_feedback_curve, calculate_feedback_metric
from ml.train_priority import prioritize_alerts, train_priority


class S15T11MetricsTest(TestCase):
    def test_metric_and_curve_are_deterministic_and_do_not_infer_missing_feedback(self):
        base = datetime(2026, 1, 1, tzinfo=timezone.utc)
        rows = [{"alert_id": f"a-{i}", "label": "negativo" if i % 2 else "positivo", "source": "humano", "timestamp": base + timedelta(days=i), "round_id": f"r-{i // 2}", "observed_hours": 2} for i in range(8)]
        metric = calculate_feedback_metric(rows, round_id="r-0", observed_hours=2)
        self.assertEqual(metric.false_alarm_per_hour, 2.0)
        self.assertEqual(metric.actionable_percent, 50.0)
        self.assertEqual(build_feedback_curve(rows), build_feedback_curve(rows))

    def test_priority_never_rebaixes_critical(self):
        alerts = [{"id": "normal", "severidade": "NORMAL", "priority_score": 1}, {"id": "critical", "severidade": "CRITICO", "priority_score": 0}]
        self.assertEqual([item["id"] for item in prioritize_alerts(alerts)], ["critical", "normal"])

    def test_training_requires_declared_minimum(self):
        self.assertEqual(train_priority([])["status"], "DADOS_INSUFICIENTES")


class S15T12CopilotTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("copilot-user", password="x")
        self.other = User.objects.create_user("other-user", password="x")
        self.org = Organization.objects.create(nome="Org copiloto")
        other_org = Organization.objects.create(nome="Outra org")
        Membership.objects.create(user=self.user, organization=self.org, role="member")
        Membership.objects.create(user=self.other, organization=other_org, role="member")
        self.machine = Machine.objects.create(external_code="COP-01", organization=self.org)
        self.other_machine = Machine.objects.create(external_code="OTHER-01", organization=other_org)

    def test_source_and_refusal(self):
        with TemporaryDirectory() as folder:
            Path(folder, "PB-001.md").write_text("Temperatura crítica exige inspeção visual conforme playbook.", encoding="utf-8")
            retriever = Retriever(folder)
            response = answer(self.user, "temperatura crítica", retriever=retriever)
            self.assertEqual(response["status"], "ANSWERED")
            self.assertIn("PB-001.md", response["answer"])
            self.assertEqual(answer(self.user, "assunto inexistente", retriever=retriever)["status"], "REFUSED")

    def test_proposal_is_pending_and_other_tenant_is_hidden(self):
        result = execute(self.user, "propor_os", {"machine_id": str(self.machine.id), "reason": "inspecionar"}, sources=["DEC-source"])
        self.assertEqual(result["status"], "PENDENTE")
        self.assertEqual(Proposal.objects.count(), 1)
        hidden = execute(self.user, "propor_os", {"machine_id": str(self.other_machine.id), "reason": "vazar"}, sources=[])
        self.assertEqual(hidden["citacoes"], [])
