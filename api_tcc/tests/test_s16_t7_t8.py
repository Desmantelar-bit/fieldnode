import json
from datetime import timedelta

from django.db import connection
from django.test import TestCase
from django.utils import timezone

from api_tcc.models import AuditChain, AuditLog, Decision, Event, LeituraTelemetria, Machine, MachineSpec, Organization
from api_tcc.services.chain import append, verify_chain
from api_tcc.services.whatif import cenarios, p_cruzar


class WhatIfTests(TestCase):
    def test_tendencia_conhecida_produz_probabilidade_coerente_e_tres_cenarios(self):
        serie = [1.0, 2.0, 3.0, 4.0, 5.0]
        self.assertGreater(p_cruzar(serie, 10, 24), 0.5)
        result = cenarios(serie, 10, {"afetados": [{"codigo": "TRANS-1"}]})
        self.assertEqual(result["status"], "estimativa_confiavel")
        self.assertEqual([item["nome"] for item in result["cenarios"]], ["agora", "+4 h", "+24 h"])
        self.assertEqual(result["cenarios"][1]["consequencia_grafo"][0]["codigo"], "TRANS-1")

    def test_serie_ruidosa_recusa_estimativa(self):
        serie = [10.0, 30.0, 5.0, 28.0, 7.0, 25.0]
        self.assertIsNone(p_cruzar(serie, 40, 24))
        self.assertEqual(cenarios(serie, 40)["status"], "sem_estimativa_confiavel")


class AuditChainTests(TestCase):
    def test_adulteracao_sql_aponta_primeiro_elo_quebrado(self):
        append("Decision", "d-1", {"status": "PENDENTE"}, hlc=(1, 0, "node-a"))
        append("WorkOrder", "o-1", {"status": "ABERTA"}, hlc=(2, 0, "node-a"))
        self.assertTrue(verify_chain()["valid"])
        with connection.cursor() as cursor:
            cursor.execute("UPDATE api_tcc_auditchain SET payload = %s WHERE seq = %s", [json.dumps({"status": "ALTERADA"}), 2])
        result = verify_chain()
        self.assertFalse(result["valid"])
        self.assertEqual(result["first_broken_seq"], 2)

    def test_servico_de_auditoria_encadeia_fato(self):
        AuditLog.objects.create(action="direct.test", result="allowed")
        # Escritas legadas diretas continuam legadas; o caminho central gera a prova.
        from api_tcc.services.audit import record
        record("decision.test", None, metadata={"ok": True})
        self.assertEqual(AuditChain.objects.count(), 1)
