"""Recuperação lexical local, com escopo de organização no backend."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable

from django.conf import settings

from api_tcc.models import Decision, MaintenanceRecord
from api_tcc.permissions import get_machines_for_user


@dataclass(frozen=True)
class Source:
    source_id: str
    kind: str
    title: str
    text: str
    version: str = "current"


def _tokens(value: str) -> set[str]:
    return {token.lower() for token in re.findall(r"[\wÀ-ÿ]{3,}", value or "")}


class Retriever:
    def __init__(self, playbook_root: str | Path | None = None):
        self.playbook_root = Path(playbook_root or Path(settings.BASE_DIR) / "playbooks")

    def _playbooks(self) -> Iterable[Source]:
        if not self.playbook_root.exists():
            return []
        return [Source(f"PB-{path.name}", "playbook", path.stem, path.read_text(encoding="utf-8", errors="replace"))
                for path in sorted(self.playbook_root.rglob("*")) if path.is_file() and path.suffix.lower() in {".md", ".txt", ".yml", ".yaml"}]

    def _records(self, user) -> Iterable[Source]:
        machines = get_machines_for_user(user)
        decisions = Decision.objects.filter(machine__in=machines).select_related("machine").order_by("-criado_em")[:200]
        maintenance = MaintenanceRecord.objects.filter(machine__in=machines).select_related("machine").order_by("-data")[:200]
        return [Source(f"DEC-{item.id}", "decision", f"Decision {item.machine.external_code}", f"{item.texto}\n{item.acao_recomendada}\n{item.outcome_texto or ''}") for item in decisions] + [Source(f"OS-{item.id}", "work_order_history", f"Manutenção {item.machine.external_code}", f"{item.tipo}\n{item.observacao}\n{item.pecas}") for item in maintenance]

    def search(self, question: str, *, user, k: int = 5) -> list[Source]:
        query = _tokens(question)
        candidates = list(self._playbooks()) + list(self._records(user))
        scored = []
        for source in candidates:
            terms = _tokens(source.title + " " + source.text)
            score = len(query & terms)
            if score:
                scored.append((score, source.source_id, source))
        return [source for _, _, source in sorted(scored, key=lambda item: (-item[0], item[1]))[:max(1, min(int(k), 10))]]
