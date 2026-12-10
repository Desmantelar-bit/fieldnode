"""Recuperação lexical local, com escopo de organização no backend."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import unicodedata
from typing import Iterable

from django.conf import settings

from api_tcc.models import Decision, Event, LeituraTelemetria, MaintenanceRecord, MachineSpec
from api_tcc.permissions import get_machines_for_user


@dataclass(frozen=True)
class Source:
    source_id: str
    kind: str
    title: str
    text: str
    version: str = "current"


def _tokens(value: str) -> set[str]:
    normalized = unicodedata.normalize("NFKD", value or "")
    unaccented = "".join(character for character in normalized if not unicodedata.combining(character))
    return {token.lower() for token in re.findall(r"[\w]{3,}", unaccented)}


class Retriever:
    def __init__(self, playbook_root: str | Path | None = None):
        self.playbook_root = Path(playbook_root or Path(settings.BASE_DIR) / "playbooks")

    def _playbooks(self) -> Iterable[Source]:
        if not self.playbook_root.exists():
            return []
        sources = []
        for path in sorted(self.playbook_root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".yml", ".yaml"}:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if re.search(r"(?mi)^\s*status\s*:\s*['\"]?(?:rascunho|draft)\b", text):
                continue
            sources.append(Source(f"PB-{path.name}", "playbook", path.stem, text))
        return sources

    def _records(self, user, machine=None) -> Iterable[Source]:
        machines = get_machines_for_user(user)
        if machine is not None:
            machine = machines.filter(pk=machine.pk).select_related(
                "modelo", "colheitadeira__modelo"
            ).first()
            if machine is None:
                return []
            machines = machines.filter(pk=machine.pk)
        decisions = Decision.objects.filter(machine__in=machines).select_related("machine").order_by("-criado_em")[:200]
        maintenance = MaintenanceRecord.objects.filter(machine__in=machines).select_related("machine").order_by("-data")[:200]
        sources = [
            Source(
                f"DEC-{item.id}",
                "decision",
                f"Decisão {item.machine.external_code}",
                f"{item.texto}\n{item.acao_recomendada}\nStatus: {item.status}; severidade: {item.severidade}.\n{item.outcome_texto or ''}",
            )
            for item in decisions
        ]
        sources.extend(
            Source(
                f"OS-{item.id}",
                "work_order_history",
                f"Manutenção {item.machine.external_code}",
                f"{item.tipo}\nData: {item.data}; horímetro: {item.horas_motor}; origem: {item.origem or 'não informada'}.\n{item.observacao}\n{item.pecas}",
            )
            for item in maintenance
        )

        if machine is not None:
            spec = MachineSpec.objects.filter(machine=machine).first()
            model_name = spec.modelo if spec and spec.modelo else None
            if not model_name and machine.modelo_id:
                model_name = machine.modelo.nome
            if not model_name and machine.colheitadeira_id and machine.colheitadeira.modelo_id:
                model_name = machine.colheitadeira.modelo.nome
            latest = LeituraTelemetria.objects.filter(machine=machine).order_by("-recebido_em").first()
            spec_origin = spec.origem if spec and spec.origem else "não informada"
            sources.append(Source(
                f"MACHINE-{machine.id}",
                "machine_context",
                f"Contexto da máquina {machine.external_code}",
                (
                    f"Máquina: {machine.external_code}; modelo: {model_name or 'não informado'}; "
                    f"ano: {spec.ano if spec else 'não informado'}; "
                    f"horímetro: {spec.horas_motor if spec and spec.horas_motor is not None else 'não informado'}; "
                    f"origem do cadastro: {spec_origin}."
                ),
            ))
            if latest is not None:
                sources.append(Source(
                    f"TEL-{latest.id}",
                    "telemetry",
                    f"Última telemetria {machine.external_code}",
                    (
                        f"Leitura recebida em {latest.recebido_em.isoformat()}; event_time "
                        f"{latest.timestamp.isoformat() if latest.timestamp else 'indisponível'}; "
                        f"temperatura {latest.temperatura} °C; vibração {latest.vibracao} {latest.vibracao_unit}; "
                        f"RPM {latest.rpm if latest.rpm is not None else 'indisponível'}; "
                        f"origem {latest.data_origin or 'não verificada'}; qualidade {latest.evidence_quality}; "
                        f"fonte temporal {latest.time_source}."
                    ),
                ))
            events = Event.objects.filter(
                machine=machine,
                status=Event.Status.ABERTO,
            ).select_related("leitura_origem").order_by("-criado_em")[:50]
            sources.extend(
                Source(
                    f"EVT-{event.id}",
                    "event",
                    f"Evento {machine.external_code} · {event.tipo}",
                    (
                        f"Evento aberto; atenção operacional; tipo {event.tipo}; severidade {event.severidade}; "
                        f"prioridade {event.priority_score if event.priority_score is not None else 'não calculada'}; "
                        f"qualidade da evidência {event.evidence_quality}; requer verificação "
                        f"{'sim' if event.needs_verification else 'não'}; event_time "
                        f"{event.leitura_origem.timestamp.isoformat() if event.leitura_origem and event.leitura_origem.timestamp else 'indisponível'}."
                    ),
                )
                for event in events
            )
        return sources

    def search(self, question: str, *, user, machine=None, k: int = 5) -> list[Source]:
        query = _tokens(question)
        candidates = list(self._playbooks()) + list(self._records(user, machine))
        limit = max(1, min(int(k), 10))
        scored = []
        for source in candidates:
            terms = _tokens(source.title + " " + source.text)
            score = len(query & terms)
            if score:
                scored.append((score, source.source_id, source))
        ranked = [source for _, _, source in sorted(scored, key=lambda item: (-item[0], item[1]))]
        if not ranked:
            return []
        if machine is not None:
            machine_context = next(
                (source for source in candidates if source.kind == "machine_context"),
                None,
            )
            if machine_context is not None:
                ranked = [machine_context] + [
                    source for source in ranked if source.source_id != machine_context.source_id
                ]
        return ranked[:limit]
