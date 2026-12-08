from datetime import timedelta

import pytest
from django.utils import timezone

from api_tcc.scheduler.optimizer import Job, otimizar
from api_tcc.services.reevaluation import RESULTS, avaliar


def _reading(moment, value, index, regime="trabalhando"):
    return {"id": f"r-{index}", "event_time": moment, "temperatura": value, "time_source": "ntp", "event_time_confidence": 1.0, "data_origin": "simulado", "regime": regime}


def test_s16_t5_criterio_temporal_diferencia_cessou_de_persistencia():
    base = timezone.now()
    rule = {"version": "playbook-1", "parameter": "temperatura", "threshold": 85, "direction": "above", "min_readings": 3, "cessou_at_most": 0, "persiste_at_least": .5, "before_window_minutes": 60, "after_window_minutes": 60}
    before = [_reading(base + timedelta(minutes=i), 90, i) for i in range(3)]
    assert avaliar(before, [_reading(base + timedelta(minutes=10 + i), 70, i + 3) for i in range(3)], rule) == RESULTS.SINTOMA_CESSOU
    assert avaliar(before, [_reading(base + timedelta(minutes=10 + i), 90, i + 3) for i in range(3)], rule) == RESULTS.SINTOMA_PERSISTE


def test_s16_t6_agenda_respeita_mecanico_janela_dependencia_e_plm():
    jobs = [Job("a", duration_slots=2, latest_finish=12, risk_weight=4, eligible_mechanics=("m1",)), Job("b", duration_slots=2, earliest_start=0, latest_finish=16, risk_weight=1, eligible_mechanics=("m1",), dependencies=("a",))]
    result = otimizar(jobs, availability={"m1": [(0, 16)]}, stock={}, H=16)
    assert result.status == "OPTIMAL"
    assert result.agenda[0]["job_id"] == "a"
    assert result.agenda[1]["start_slot"] >= result.agenda[0]["end_slot"]


def test_s16_t6_peca_ausente_e_diagnosticada_sem_fabricar_agenda():
    result = otimizar([Job("a", duration_slots=1, latest_finish=8, eligible_mechanics=("m1",), required_parts={"P-1": 1})], availability={"m1": [(0, 8)]}, stock={}, H=8)
    assert result.status == "INFEASIBLE"
    assert result.excluded[0]["reason"] == "PEÇA_INDISPONÍVEL:P-1"


def test_s16_t6_mesma_entrada_produz_mesma_agenda():
    jobs = [Job("b", duration_slots=1, latest_finish=8, risk_weight=1, eligible_mechanics=("m1",)), Job("a", duration_slots=1, latest_finish=8, risk_weight=1, eligible_mechanics=("m1",))]
    kwargs = {"availability": {"m1": [(0, 8)]}, "stock": {}, "H": 8}
    first, second = otimizar(jobs, **kwargs), otimizar(list(reversed(jobs)), **kwargs)
    assert first.input_hash == second.input_hash
    assert first.agenda == second.agenda
