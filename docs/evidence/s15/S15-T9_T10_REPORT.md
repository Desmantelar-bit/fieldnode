# S15-T9 + S15-T10 - estado verificável

## Entregue em software

- `ml/registry/lifecycle.py` registra versões imutáveis, estados `treinado`,
  `sombra`, `campeao` e `aposentado`, auditoria, gate D-39, rollback e estado
  explícito de sincronização com gateway.
- O gate exige evidência de avaliação, compara PR-AUC, falsos alarmes por hora
  e TTD, e devolve `APROVADO`, `REJEITADO` ou `DEFER`. Hash de artefato
  divergente ou ausente bloqueia a promoção.
- `execute_shadow` calcula a saída do challenger sem alterar a saída oficial e
  registra divergência, latência e falha.
- `api_tcc/services/drift.py` calcula PSI por feature, KS, tamanho das amostras
  e estados `NORMAL`, `SUSPEITO`, `DRIFT_DETECTADO` e
  `DADOS_INSUFICIENTES`. PSI acima de 0,25 é limiar operacional provisório.
- `api_tcc/management/commands/treinar.py` treina e registra um artefato sem
  promoção automática. `promover` e `reverter_modelo` executam as transições.
- `knowledge/falhas.yml` e `api_tcc/services/diagnostico.py` entregam ranking
  determinístico por regras, evidências favoráveis/contrárias, verificações e
  `dados_faltantes`. A regra inicial permanece `rascunho` sem revisor técnico.

## Verificações executadas

| Verificação | Resultado |
|---|---|
| `python -m compileall` nos módulos alterados | VERIFICADO |
| smoke manual de gate rejeitando challenger pior e PSI induzido | VERIFICADO |
| `manage.py test api_tcc.tests.test_s5_regime_training` | VERIFICADO, 4 testes |
| suíte pytest | NÃO VERIFICADO: `pytest` não está instalado no `.venv` |

## Limites que permanecem

- Não há gateway físico de produção confirmado. Promoção e rollback registram
  `SINCRONIZACAO_PENDENTE` quando nenhum gateway é fornecido; isso não é ACK
  físico.
- Não há mecânico formalmente identificado/revisor verificável. Por isso a
  regra diagnóstica não entra em produção e toda saída é explicitamente uma
  hipótese.
- A meta de 80% dos cenários do rig não foi declarada atingida: ainda não há
  tabela de acerto executada para uma base revisada por mecânico.
