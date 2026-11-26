from unittest.mock import patch

from django.test import SimpleTestCase

from api_tcc.ia.model_registry import ModelInvalid, ModelMissing
from api_tcc.ml.runner import infer


class LocalInferenceRunnerTest(SimpleTestCase):
    window = [
        {"temperatura": 70.0, "vibracao": 0.4, "rpm": 1800.0},
        {"temperatura": 71.0, "vibracao": 0.4, "rpm": 1800.0},
    ]

    @patch("api_tcc.ml.runner.registry.active", side_effect=ModelMissing("ausente"))
    def test_modelo_ausente_usa_baseline(self, _active):
        result = infer(self.window)
        self.assertEqual(result.state, "modelo_ausente")
        self.assertEqual(result.method, "EWMA_CUSUM_RULES")

    @patch("api_tcc.ml.runner.registry.active", side_effect=ModelInvalid("corrompido"))
    def test_modelo_invalido_usa_baseline(self, _active):
        self.assertEqual(infer(self.window).state, "modelo_invalido")

    @patch("api_tcc.ml.runner.registry.active", return_value=(object(), {"min_window": 3}))
    def test_dados_insuficientes_nao_executa_ml(self, _active):
        result = infer(self.window)
        self.assertEqual(result.state, "dados_insuficientes")
        self.assertEqual(result.seal, "Baseline estat\u00edstico")

    @patch("api_tcc.ml.runner.registry.active")
    def test_modelo_ok_identifica_inferencia_ml(self, active):
        class Model:
            def decision_function(self, _rows):
                return [0.4]

            def predict(self, _rows):
                return [1]

        active.return_value = (Model(), {"model_id": "m1", "model_version": "v1", "min_window": 1})
        result = infer(self.window)
        self.assertEqual(result.state, "modelo_ok")
        self.assertEqual(result.method, "ISOLATION_FOREST")
