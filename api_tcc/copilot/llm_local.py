"""Contratos e adaptadores de LLM do copiloto.

Nenhum adaptador baixa modelos ou concede permissões. O contexto autorizado é
montado pelo copiloto antes da chamada e toda ação continua atrás de proposta.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import time
from typing import Protocol

import requests


class LLMError(RuntimeError):
    """Falha controlada de um provedor de linguagem."""


class LLM(Protocol):
    name: str

    def generate(self, prompt: str, max_tokens: int, timeout: float) -> str:
        ...


@dataclass(frozen=True)
class Generation:
    text: str
    provider: str
    latency_ms: float
    attempts: int = 1


class LocalLLM:
    """Cliente para runtimes locais com API Ollama compatível."""

    name = "local"

    def __init__(self, *, base_url: str | None = None, model: str | None = None, session=None):
        self.base_url = (base_url or os.getenv("FIELDNODE_LOCAL_LLM_URL", "http://127.0.0.1:11434")).rstrip("/")
        self.model = model or os.getenv("FIELDNODE_LOCAL_LLM_MODEL", "")
        self.session = session or requests.Session()

    @property
    def configured(self) -> bool:
        return bool(self.model)

    def generate(self, prompt: str, max_tokens: int, timeout: float) -> str:
        if not self.configured:
            raise LLMError("provedor local sem modelo configurado")
        try:
            response = self.session.post(
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False,
                      "options": {"num_predict": max(1, int(max_tokens))}},
                timeout=max(0.01, float(timeout)),
            )
            response.raise_for_status()
            text = response.json().get("response", "")
        except (requests.RequestException, ValueError, TypeError, AttributeError) as exc:
            raise LLMError(f"provedor local indisponível: {type(exc).__name__}") from None
        if not isinstance(text, str) or not text.strip():
            raise LLMError("provedor local retornou resposta vazia")
        return text.strip()


class GeminiLLM:
    """Adaptador mínimo do endpoint Gemini; a chave nunca entra no log."""

    name = "gemini"

    def __init__(self, *, api_key: str | None = None, model: str | None = None, session=None):
        self.api_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")
        self.model = model or os.getenv("FIELDNODE_GEMINI_MODEL", "gemini-2.5-flash")
        self.session = session or requests.Session()

    @property
    def configured(self) -> bool:
        return bool(self.api_key.strip())

    def generate(self, prompt: str, max_tokens: int, timeout: float) -> str:
        if not self.configured:
            raise LLMError("Gemini sem chave configurada")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        try:
            response = self.session.post(
                url,
                headers={"x-goog-api-key": self.api_key},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"maxOutputTokens": max(1, int(max_tokens))}},
                timeout=max(0.01, float(timeout)),
            )
            response.raise_for_status()
            parts = response.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
            text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
        except (requests.RequestException, ValueError, TypeError, AttributeError, IndexError) as exc:
            raise LLMError(f"Gemini indisponível: {type(exc).__name__}") from None
        if not text.strip():
            raise LLMError("Gemini retornou resposta vazia")
        return text.strip()


class TemplateLLM:
    name = "template"

    def generate(self, prompt: str, max_tokens: int, timeout: float) -> str:
        del prompt, max_tokens, timeout
        return "Não há provedor de linguagem disponível; consulte as fontes estruturadas exibidas."


@dataclass
class Circuit:
    failures: int = 0
    state: str = "AVAILABLE"
    opened_at: float | None = None

    def failure(self, threshold: int, now: float) -> None:
        self.failures += 1
        if self.failures >= threshold:
            self.state = "OPEN"
            self.opened_at = now
        else:
            self.state = "DEGRADED"

    def success(self) -> None:
        self.failures = 0
        self.state = "AVAILABLE"
        self.opened_at = None


class ProviderManager:
    """Fallback local -> Gemini -> template, com no máximo um retry local."""

    def __init__(self, local: LLM | None = None, gemini: LLM | None = None,
                 template: LLM | None = None, *, timeout: float = 2.0,
                 max_tokens: int = 256, retry_local: int = 1,
                 failure_threshold: int = 3, cooldown: float = 30.0, clock=time.monotonic):
        self.local = local or LocalLLM()
        self.gemini = gemini or GeminiLLM()
        self.template = template or TemplateLLM()
        self.timeout, self.max_tokens = timeout, max_tokens
        self.retry_local, self.failure_threshold, self.cooldown, self.clock = retry_local, failure_threshold, cooldown, clock
        self.circuits = {"local": Circuit(), "gemini": Circuit()}

    def _allowed(self, name: str) -> bool:
        circuit = self.circuits[name]
        if circuit.state != "OPEN":
            return True
        if circuit.opened_at is not None and self.clock() - circuit.opened_at >= self.cooldown:
            circuit.state = "HALF_OPEN"
            return True
        return False

    def generate(self, prompt: str, *, timeout: float | None = None, max_tokens: int | None = None) -> Generation:
        started = self.clock()
        timeout, max_tokens = timeout or self.timeout, max_tokens or self.max_tokens
        for name, provider, attempts in (("local", self.local, self.retry_local + 1), ("gemini", self.gemini, 1)):
            if not self._allowed(name) or not getattr(provider, "configured", True):
                continue
            for attempt in range(attempts):
                try:
                    text = provider.generate(prompt, max_tokens, timeout)
                    self.circuits[name].success()
                    return Generation(text, name, (self.clock() - started) * 1000, attempt + 1)
                except (LLMError, TimeoutError, requests.RequestException):
                    self.circuits[name].failure(self.failure_threshold, self.clock())
        return Generation(self.template.generate(prompt, max_tokens, timeout), "template", (self.clock() - started) * 1000)
