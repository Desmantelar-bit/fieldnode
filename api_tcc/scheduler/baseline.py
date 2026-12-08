"""Baseline determinística: ordem de chegada, usando o mesmo solver de restrições."""
from .optimizer import Job, ScheduleResult, otimizar


def agenda_por_chegada(jobs: list[Job], *, availability, stock, H=7 * 48) -> ScheduleResult:
    # A baseline usa chegada como ordem estável; o solver apenas encaixa os jobs
    # nessa ordem por meio de dependências artificiais, sem relaxar restrições.
    ordered = sorted(jobs, key=lambda job: (job.earliest_start, job.job_id))
    chained = [job if index == 0 else Job(**{**job.__dict__, "dependencies": tuple(set(job.dependencies) | {ordered[index - 1].job_id})}) for index, job in enumerate(ordered)]
    return otimizar(chained, availability=availability, stock=stock, H=H)
