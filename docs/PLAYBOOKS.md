# Biblioteca de playbooks e prescription.v2

Esta biblioteca é a fonte controlada de procedimentos que o motor pode compor. Um achado, uma hipótese ou um texto gerado por IA não cria procedimento. Sem playbook vigente, a saída é `SEM_PLAYBOOK_VALIDO` e contém apenas achado, evidências, limitações e pedido de revisão humana.

## Estado real

Os oito arquivos em `playbooks/rascunhos/` são esqueletos de governança, não instruções de manutenção. Não há evidência no repositório de revisão mecânica identificável; portanto, a quantidade de playbooks vigentes é zero. A regra `sensor_temp_travado` também existe em `knowledge/falhas.yml` como diagnóstico rascunho, não como procedimento.

## Contrato

`playbooks/schema.json` define a forma canônica YAML: identidade, governança, segurança, passos, ferramentas, peças, tempo e verificação. `api_tcc.services.playbooks` valida os campos, datas, ordem dos passos, evidências, hash e referências cadastradas quando um catálogo é fornecido.

O hash é SHA-256 do YAML normalizado em JSON, excluindo apenas o próprio campo `hash_conteudo`. Uma versão usada em uma prescrição nunca deve ser editada; uma mudança cria nova versão.

## Governança

`rascunho -> em_revisao -> revisado -> vigente -> reavaliacao -> aposentado`. Rascunhos, reavaliação e aposentados não são selecionáveis. `vigente` exige revisor identificável, data de revisão, validade futura, histórico de revisão, hash íntegro, passos com evidências e critérios de verificação. Ao vencer, `marcar_reavaliacao_se_vencido` aplica o selo `VENCIDO_REQUER_REAVALIACAO`; o procedimento deixa de ser selecionável até nova revisão. O campo do revisor não substitui identidade autenticada: essa integração ainda é dependência de governança.

Não existe prazo universal. `validade_ate` deve ser definido pela política aprovada para aquele procedimento. Sem a política ou revisão real, o arquivo permanece bloqueado.

## Motor prescription.v2

`api_tcc.services.prescricao_v2.compor_prescricao_v2(decision)` seleciona por `regra_id`, hipóteses compatíveis, estado, validade e integridade. Os passos, avisos e critérios vêm exclusivamente do playbook. Tempo sem fonte retorna `null` com origem `NAO_INFORMADO`; estoque, responsável e prazo não são presumidos.

`persistir_prescricao_v2` grava um snapshot imutável em `Prescription`, ligado à Decision, máquina e organização. A rota `POST /api/prescription-v2/<decision_id>/` registra a composição; `GET` retorna o snapshot salvo ou uma prévia. A autorização segue a máquina e a organização da Decision.

A aprovação humana e a criação da WorkOrder continuam sendo fluxos separados. Uma Prescription não autoriza execução de manutenção.

## Validação

Use `validar_playbook(data)` para validação em software e `hash_playbook(data)` para conferir a versão. Execute `python -m pytest` para a suíte; testes físicos, revisão mecânica, estoque real e validação em campo continuam pendentes.
