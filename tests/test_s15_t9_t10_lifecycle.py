import json
from pathlib import Path

from api_tcc.services.drift import report_drift
from api_tcc.services.diagnostico import diagnosticar
from ml.registry.lifecycle import LifecycleRegistry, ModelState, ModelVersion, PromotionStatus, execute_shadow


def model(version, state=ModelState.TREINADO, **metrics):
    return ModelVersion("anomalia", version, "dataset", {"features": ["temperatura"]}, metrics, None, state)


def test_gate_rejeita_challenger_pior(tmp_path):
    registry = LifecycleRegistry(tmp_path / "registry.json")
    champion = registry.register(model("1", ModelState.CAMPEAO, pr_auc=.8, fpr_h=.2, ttd=10))
    challenger = registry.register(model("2", pr_auc=.7, fpr_h=.1, ttd=9))
    result = registry.promote(challenger.key, dados_teste={"hash": "protected"})
    assert result.status == PromotionStatus.REJEITADO
    assert registry.champion("anomalia").key == champion.key


def test_drift_induzido_e_sombra_preservam_oficial(tmp_path):
    report = report_drift({"temperatura": [10] * 50}, {"temperatura": [90] * 50})
    assert report.state == "DRIFT_DETECTADO"
    registry = LifecycleRegistry(tmp_path / "registry.json")
    champion = registry.register(model("1", ModelState.CAMPEAO, pr_auc=.8, fpr_h=.2, ttd=10))
    challenger = registry.register(model("2", ModelState.SOMBRA, pr_auc=.8, fpr_h=.2, ttd=10))
    results = execute_shadow(champion=champion, challenger=challenger, rows=[{"id": "evt-1"}], predict=lambda m, _: m.versao, registry=registry)
    assert results[0].champion_output == "1"
    assert results[0].shadow_output == "2"
    assert registry._read()["shadow"][0]["input_id"] == "evt-1"


def test_rollback_restaura_anterior_e_marca_gateway_pendente(tmp_path):
    registry = LifecycleRegistry(tmp_path / "registry.json")
    registry.register(model("1", ModelState.CAMPEAO, pr_auc=.8, fpr_h=.2, ttd=10))
    registry.register(model("2", pr_auc=.9, fpr_h=.1, ttd=9))
    registry.promote("anomalia:2", dados_teste={"hash": "protected"})
    restored = registry.rollback("anomalia", motivo="regressão observada")
    assert restored.key == "anomalia:1"
    assert registry._read()["gateway"]["status"] == "SINCRONIZACAO_PENDENTE"


def test_diagnostico_expone_hipotese_e_dado_faltante(tmp_path):
    rule = {"id": "sensor", "nome": "Sensor possivelmente travado", "sintomas": [{"campo": "temperatura", "condicao": "valor_repetido >= 3"}], "condicoes": [], "regimes_compativeis": ["trabalhando"], "dados_necessarios": ["temperatura", "rpm", "historico"], "verificacoes": ["conferir conector"]}
    result = diagnosticar({"temperatura": 80, "regime": "trabalhando"}, history=[{"temperatura": 80}, {"temperatura": 80}, {"temperatura": 80}], rules=[rule])
    assert result[0]["id"] == "sensor"
    assert "rpm" in result[0]["dados_faltantes"]
    assert "hipótese" in result[0]["status"]
