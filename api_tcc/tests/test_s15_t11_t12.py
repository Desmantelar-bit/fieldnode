from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api_tcc.api.views_copilot import CopilotView
from api_tcc.copilot.agent import answer
from api_tcc.copilot.retriever import Retriever, _tokens
from api_tcc.copilot.tools import execute
from api_tcc.models import Decision, Event, Machine, MachineSpec, Membership, Organization, Proposal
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
            self.assertEqual(
                answer(self.user, "assunto inexistente", machine=self.machine, retriever=retriever)["status"],
                "REFUSED",
            )

    def test_draft_playbooks_are_not_retrieved_as_operational_sources(self):
        with TemporaryDirectory() as folder:
            Path(folder, "draft.yml").write_text(
                "status: rascunho\nprocedimento: temperatura atenção\n",
                encoding="utf-8",
            )
            Path(folder, "approved.md").write_text(
                "Temperatura atenção: verificar a fonte de dados antes de agir.",
                encoding="utf-8",
            )
            sources = Retriever(folder).search(
                "temperatura atenção",
                user=self.user,
            )

        self.assertEqual([source.source_id for source in sources], ["PB-approved.md"])

    def test_selected_machine_context_and_records_are_scoped(self):
        own_decision = Decision.objects.create(
            machine=self.machine,
            texto="Temperatura elevada observada.",
            acao_recomendada="Verificar o sensor.",
            severidade="ATENCAO",
        )
        other_decision = Decision.objects.create(
            machine=self.other_machine,
            texto="Temperatura crítica observada.",
            acao_recomendada="Verificar o sensor.",
            severidade="CRITICO",
        )
        MachineSpec.objects.create(
            machine=self.machine,
            modelo="Modelo de demonstração",
            horas_motor="1500.00",
            origem="simulado",
        )

        sources = Retriever().search(
            "temperatura elevada",
            user=self.user,
            machine=self.machine,
        )
        source_ids = {source.source_id for source in sources}

        self.assertIn(f"DEC-{own_decision.id}", source_ids)
        self.assertNotIn(f"DEC-{other_decision.id}", source_ids)
        self.assertIn(f"MACHINE-{self.machine.id}", source_ids)
        hidden_sources = Retriever().search(
            "temperatura crítica",
            user=self.user,
            machine=self.other_machine,
        )
        self.assertNotIn(
            f"MACHINE-{self.other_machine.id}",
            {source.source_id for source in hidden_sources},
        )

    def test_copilot_answers_attention_question_with_selected_machine_event(self):
        event = Event.objects.create(
            machine=self.machine,
            tipo=Event.Tipo.TEMP_ALTA,
            severidade=Event.Severidade.CRITICO,
        )
        other_event = Event.objects.create(
            machine=self.other_machine,
            tipo=Event.Tipo.TEMP_ALTA,
            severidade=Event.Severidade.CRITICO,
        )
        request = APIRequestFactory().post(
            "/api/copilot/",
            {"question": "O que merece atenção agora?", "machine_id": self.machine.external_code},
            format="json",
        )
        force_authenticate(request, user=self.user)

        response = CopilotView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        source_ids = {source["source_id"] for source in response.data["sources"]}
        self.assertIn(f"MACHINE-{self.machine.id}", source_ids)
        self.assertIn(f"EVT-{event.id}", source_ids)
        self.assertNotIn(f"EVT-{other_event.id}", source_ids)

    def test_portuguese_accents_match_legacy_terms(self):
        self.assertEqual(_tokens("manutenção"), _tokens("MANUTENCAO"))
        self.assertEqual(_tokens("atenção"), _tokens("ATENCAO"))

    def test_copilot_rejects_machine_outside_membership(self):
        request = APIRequestFactory().post(
            "/api/copilot/",
            {"question": "O que merece atenção?", "machine_id": self.other_machine.external_code},
            format="json",
        )
        force_authenticate(request, user=self.user)

        response = CopilotView.as_view()(request)

        self.assertEqual(response.status_code, 404)

    def test_proposal_is_pending_and_other_tenant_is_hidden(self):
        result = execute(self.user, "propor_os", {"machine_id": str(self.machine.id), "reason": "inspecionar"}, sources=["DEC-source"])
        self.assertEqual(result["status"], "PENDENTE")
        self.assertEqual(Proposal.objects.count(), 1)
        hidden = execute(self.user, "propor_os", {"machine_id": str(self.other_machine.id), "reason": "vazar"}, sources=[])
        self.assertEqual(hidden["citacoes"], [])
