"""Explicações factuais de uma proposta de agenda."""
from .optimizer import Job, ScheduleResult


def explicar(result: ScheduleResult, jobs: list[Job]) -> dict:
    by_id = {job.job_id: job for job in jobs}
    return {"status": result.status, "objective": result.objective, "input_hash": result.input_hash, "scheduled": [{**item, "explanation": f"agendado dentro do PLM {by_id[item['job_id']].latest_finish}; mecânico escolhido entre os elegíveis cadastrados", "parts": by_id[item['job_id']].required_parts} for item in result.agenda], "excluded": list(result.excluded), "solver": result.solver}
