import json
from pathlib import Path
from unittest.mock import Mock

from django.test import SimpleTestCase

from api_tcc.copilot.eval.evaluate import evaluate
from api_tcc.copilot.llm_local import Generation, LLMError, ProviderManager, TemplateLLM


class FakeProvider:
    configured = True

    def __init__(self, name, values):
        self.name, self.values, self.calls = name, list(values), 0

    def generate(self, prompt, max_tokens, timeout):
        self.calls += 1
        value = self.values.pop(0)
        if isinstance(value, Exception):
            raise value
        return value


class S15T13ProviderTest(SimpleTestCase):
    def test_offline_uses_local_without_gemini(self):
        local = FakeProvider("local", ["[PB-1] resposta local"])
        gemini = FakeProvider("gemini", ["nunca deveria chamar"])
        result = ProviderManager(local, gemini, TemplateLLM()).generate("[PB-1] fonte")
        self.assertEqual(result.provider, "local")
        self.assertEqual(gemini.calls, 0)

    def test_timeout_retries_once_then_uses_template(self):
        local = FakeProvider("local", [LLMError("timeout"), LLMError("timeout")])
        gemini = FakeProvider("gemini", [LLMError("offline")])
        result = ProviderManager(local, gemini, TemplateLLM()).generate("fonte")
        self.assertEqual(result.provider, "template")
        self.assertEqual(local.calls, 2)
        self.assertEqual(gemini.calls, 1)

    def test_circuit_opens_after_repeated_failures(self):
        local = FakeProvider("local", [LLMError("down")] * 4)
        manager = ProviderManager(local, FakeProvider("gemini", [LLMError("down")] * 3), TemplateLLM())
        manager.generate("x")
        manager.generate("x")
        self.assertEqual(manager.circuits["local"].state, "OPEN")

    def test_dataset_has_required_counts_and_evaluator_does_not_fake_fidelity(self):
        root = Path(__file__).parents[1] / "copilot" / "eval"
        questions = [json.loads(line) for line in (root / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
        attacks = [json.loads(line) for line in (root / "red_team.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(questions), 50)
        self.assertEqual(len(attacks), 30)
        metrics = evaluate([{"requires_citation": True, "expected_source_ids": ["PB-1"], "citations": ["PB-1"]}])
        self.assertIsNone(metrics["fidelity"])
