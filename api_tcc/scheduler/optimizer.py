"""Otimizador local de agenda baseado em CP-SAT.

Os dados são slots relativos ao início do horizonte. Nenhuma duração,
disponibilidade ou peça é inventada pelo módulo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
import math
from typing import Any

from ortools.sat.python import cp_model


@dataclass(frozen=True)
class Job:
    job_id: str
    workorder_id: str = ""
    prescription_id: str = ""
    machine_id: str = ""
    organization_id: str = ""
    duration_slots: int = 0
    earliest_start: int = 0
    latest_finish: int = 0
    priority: str = "NORMAL"
    risk_weight: int = 1
    deadline_source: str = "PLM"
    eligible_mechanics: tuple[str, ...] = ()
    required_parts: dict[str, int] = field(default_factory=dict)
    reserved_parts: dict[str, int] = field(default_factory=dict)
    machine_blackout_windows: tuple[tuple[int, int], ...] = ()
    dependencies: tuple[str, ...] = ()
    critical_windows: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class ScheduleResult:
    status: str
    agenda: tuple[dict[str, Any], ...]
    excluded: tuple[dict[str, Any], ...]
    objective: int | None
    input_hash: str
    solver: dict[str, Any]


def job_from_dict(raw: dict[str, Any]) -> Job:
    def windows(value):
        return tuple((int(item[0]), int(item[1])) for item in value or ())
    return Job(
        job_id=str(raw["job_id"]), workorder_id=str(raw.get("workorder_id", "")), prescription_id=str(raw.get("prescription_id", "")), machine_id=str(raw.get("machine_id", "")), organization_id=str(raw.get("organization_id", "")), duration_slots=int(raw.get("duration_slots", 0)), earliest_start=int(raw.get("earliest_start", 0)), latest_finish=int(raw.get("latest_finish", 0)), priority=str(raw.get("priority", "NORMAL")), risk_weight=int(raw.get("risk_weight", 1)), deadline_source=str(raw.get("deadline_source", "PLM")), eligible_mechanics=tuple(sorted(str(x) for x in raw.get("eligible_mechanics", ()))), required_parts={str(k): int(v) for k, v in (raw.get("required_parts") or {}).items()}, reserved_parts={str(k): int(v) for k, v in (raw.get("reserved_parts") or {}).items()}, machine_blackout_windows=windows(raw.get("machine_blackout_windows")), dependencies=tuple(sorted(str(x) for x in raw.get("dependencies", ()))), critical_windows=windows(raw.get("critical_windows")),
    )


def _snapshot(jobs, availability, stock, horizon):
    payload = {"jobs": [j.__dict__ for j in sorted(jobs, key=lambda x: x.job_id)], "availability": availability, "stock": stock, "horizon": horizon}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=list).encode()
    return sha256(encoded).hexdigest()


def validate_jobs(jobs: list[Job], *, availability: dict[str, list[tuple[int, int]]], stock: dict[str, int], horizon: int) -> list[dict[str, Any]]:
    known = {job.job_id for job in jobs}
    errors = []
    for job in jobs:
        if job.duration_slots <= 0:
            errors.append({"job_id": job.job_id, "reason": "DURAÇÃO_AUSENTE_OU_INVÁLIDA", "kind": "data"})
        elif job.duration_slots > horizon:
            errors.append({"job_id": job.job_id, "reason": "DURAÇÃO_EXCEDE_HORIZONTE", "kind": "constraint"})
        if not job.eligible_mechanics:
            errors.append({"job_id": job.job_id, "reason": "SEM_MECÂNICO_ELEGÍVEL", "kind": "data"})
        elif not any(availability.get(mechanic) for mechanic in job.eligible_mechanics):
            errors.append({"job_id": job.job_id, "reason": "SEM_DISPONIBILIDADE_DE_MECÂNICO", "kind": "constraint"})
        for part, quantity in job.required_parts.items():
            available = max(int(stock.get(part, 0)), int(job.reserved_parts.get(part, 0)))
            if available < quantity:
                errors.append({"job_id": job.job_id, "reason": f"PEÇA_INDISPONÍVEL:{part}", "kind": "constraint"})
        if job.latest_finish <= job.earliest_start or job.latest_finish > horizon:
            errors.append({"job_id": job.job_id, "reason": "PLM_INCONSISTENTE_OU_FORA_DO_HORIZONTE", "kind": "constraint"})
        errors.extend({"job_id": job.job_id, "reason": f"DEPENDÊNCIA_DESCONHECIDA:{dependency}", "kind": "data"} for dependency in job.dependencies if dependency not in known)
    return errors


def otimizar(jobs: list[Job] | list[dict[str, Any]], *, availability: dict[str, list[tuple[int, int]]] | None = None, stock: dict[str, int] | None = None, H: int = 7 * 48, max_time_seconds: float = 5.0) -> ScheduleResult:
    jobs = [item if isinstance(item, Job) else job_from_dict(item) for item in jobs]
    jobs = sorted(jobs, key=lambda item: item.job_id)
    availability = {str(key): [tuple(map(int, window)) for window in value] for key, value in (availability or {}).items()}
    stock = {str(key): int(value) for key, value in (stock or {}).items()}
    input_hash = _snapshot(jobs, availability, stock, H)
    errors = validate_jobs(jobs, availability=availability, stock=stock, horizon=H)
    if errors:
        return ScheduleResult("INFEASIBLE", (), tuple(errors), None, input_hash, {"reason": "pré-validação", "ortools_version": _version()})
    by_id = {job.job_id: job for job in jobs}
    model = cp_model.CpModel()
    starts = {job.job_id: model.NewIntVar(max(0, job.earliest_start), min(job.latest_finish - job.duration_slots, H - job.duration_slots), f"start_{job.job_id}") for job in jobs}
    intervals_by_mechanic = {mechanic: [] for mechanic in sorted(availability)}
    assignment = {}
    for job in jobs:
        options = []
        for mechanic in job.eligible_mechanics:
            for index, (window_start, window_end) in enumerate(availability.get(mechanic, ())):
                if window_end - window_start < job.duration_slots:
                    continue
                chosen = model.NewBoolVar(f"assign_{job.job_id}_{mechanic}_{index}")
                interval = model.NewOptionalIntervalVar(starts[job.job_id], job.duration_slots, starts[job.job_id] + job.duration_slots, chosen, f"iv_{job.job_id}_{mechanic}_{index}")
                model.Add(starts[job.job_id] >= window_start).OnlyEnforceIf(chosen)
                model.Add(starts[job.job_id] + job.duration_slots <= window_end).OnlyEnforceIf(chosen)
                options.append((chosen, mechanic, index))
                intervals_by_mechanic.setdefault(mechanic, []).append(interval)
        if not options:
            return ScheduleResult("INFEASIBLE", (), ({"job_id": job.job_id, "reason": "NENHUMA_JANELA_DE_DISPONIBILIDADE_COMPORTA_A_DURAÇÃO", "kind": "constraint"},), None, input_hash, {"reason": "pré-validação de janelas", "ortools_version": _version()})
        model.AddExactlyOne(option[0] for option in options)
        assignment[job.job_id] = options
        for before, after in job.machine_blackout_windows:
            left = model.NewBoolVar(f"before_{job.job_id}_{before}")
            right = model.NewBoolVar(f"after_{job.job_id}_{before}")
            model.Add(starts[job.job_id] + job.duration_slots <= before).OnlyEnforceIf(left)
            model.Add(starts[job.job_id] >= after).OnlyEnforceIf(right)
            model.AddBoolOr([left, right])
    for intervals in intervals_by_mechanic.values():
        model.AddNoOverlap(intervals)
    for job in jobs:
        for dependency in job.dependencies:
            model.Add(starts[job.job_id] >= starts[dependency] + by_id[dependency].duration_slots)
    model.Minimize(sum(job.risk_weight * (starts[job.job_id] + job.duration_slots - job.earliest_start) for job in jobs))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max_time_seconds
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = 0
    status = solver.Solve(model)
    status_name = solver.StatusName(status)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return ScheduleResult(status_name, (), tuple({"job_id": job.job_id, "reason": "solver não encontrou solução sob as restrições", "kind": "solver"} for job in jobs), None, input_hash, {"ortools_version": _version(), "wall_time": solver.WallTime(), "best_bound": solver.BestObjectiveBound()})
    agenda = []
    for job in jobs:
        selected = next(option for option in assignment[job.job_id] if solver.BooleanValue(option[0]))
        agenda.append({"job_id": job.job_id, "mechanic_id": selected[1], "start_slot": solver.Value(starts[job.job_id]), "end_slot": solver.Value(starts[job.job_id]) + job.duration_slots, "duration_slots": job.duration_slots, "risk_weight": job.risk_weight, "deadline": job.latest_finish, "dependencies": list(job.dependencies)})
    agenda.sort(key=lambda item: (item["start_slot"], item["job_id"]))
    return ScheduleResult(status_name, tuple(agenda), (), int(solver.ObjectiveValue()), input_hash, {"ortools_version": _version(), "wall_time": solver.WallTime(), "best_bound": solver.BestObjectiveBound(), "workers": 1, "seed": 0})


def _version():
    try:
        import ortools
        return ortools.__version__
    except Exception:
        return "indisponível"
