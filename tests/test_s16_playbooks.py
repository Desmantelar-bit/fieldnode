from datetime import date

from api_tcc.services.playbooks import (
    carregar_playbooks,
    marcar_reavaliacao_se_vencido,
    resumo_governanca,
    selecionar_playbook,
    transicionar_status,
    validar_playbook,
)


def test_esqueletos_da_semana_sao_rascunhos_e_nao_selecionaveis():
    playbooks = carregar_playbooks()
    assert len(playbooks) == 8
    assert all(item["status"] == "rascunho" for item in playbooks)
    assert selecionar_playbook(regra_id="TEMP_ALTA", root="playbooks") is None


def test_vigente_sem_revisor_ou_passos_e_bloqueado():
    item = carregar_playbooks()[0] | {"status": "vigente"}
    item["governanca"] = item["governanca"] | {"data_revisao": "2026-01-01", "validade_ate": "2027-01-01"}
    result = validar_playbook(item, hoje=date(2026, 1, 2))
    assert not result.valid
    assert any("revisor" in error for error in result.errors)
    assert any("passo" in error for error in result.errors)


def test_transicoes_exigem_caminho_explicitamente_permitido():
    item = carregar_playbooks()[0]
    assert transicionar_status(item, "em_revisao")["status"] == "em_revisao"
    try:
        transicionar_status(item, "vigente")
    except ValueError:
        pass
    else:
        raise AssertionError("rascunho não pode virar vigente diretamente")


def test_playbook_vencido_volta_para_reavaliacao_com_selo():
    item = carregar_playbooks()[0] | {"status": "vigente"}
    item["governanca"] = item["governanca"] | {
        "revisado_por": "mecanico-teste",
        "data_revisao": "2026-01-01",
        "validade_ate": "2026-06-30",
        "historico_revisao": [{"versao": "0.1", "revisor": "mecanico-teste"}],
    }
    expired = marcar_reavaliacao_se_vencido(item, hoje=date(2026, 7, 1))
    assert expired["status"] == "reavaliacao"
    assert expired["governanca"]["selo"] == "VENCIDO_REQUER_REAVALIACAO"


def test_resumo_nao_confunde_arquivo_com_revisao_registrada():
    summary = resumo_governanca(carregar_playbooks())
    assert summary["total_arquivos"] == 8
    assert summary["vigente"] == 0
    assert summary["com_revisao_registrada"] == 0
