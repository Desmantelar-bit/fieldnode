# S15-T11 + S15-T12 - evidência de software

## Estado honesto

| Entrega | Estado |
|---|---|
| Métricas de feedback e curva determinística | IMPLEMENTADO; VALIDADO COM DADOS SINTÉTICOS |
| Endpoint `/api/feedback/curve/` com filtro por organização | IMPLEMENTADO; VALIDADO EM SOFTWARE |
| Componente `FalseAlarmCurve` | IMPLEMENTADO; lint e build frontend verificados |
| Classificador de priorização por sessão | IMPLEMENTADO; treinamento abaixo do mínimo e proteção de CRÍTICO testados |
| Integração com registry S15-T9/D-39 | IMPLEMENTADO; registro sem promoção automática |
| Quatro rodadas reais | BLOQUEADO POR DEPENDÊNCIA: o checkout não contém quatro rodadas reais identificáveis |
| Recuperação lexical local | IMPLEMENTADO; fontes de playbook, Decision e histórico de manutenção |
| Ferramentas de leitura | IMPLEMENTADO; ferramentas S5 existentes foram reutilizadas e `buscar_playbook` foi adicionada |
| Propostas de OS/adiamento | IMPLEMENTADO; cria `Proposal` PENDENTE, sem execução automática |
| Aprovação humana | IMPLEMENTADO; endpoint exige membership `admin` da organização da proposta |
| Conjunto S15-T14 de 50 perguntas | NÃO VERIFICADO; não foi encontrado/executado neste ciclo |

## S15-T11

Rótulo `negativo` conta como falso alarme; `positivo` e `acao_associada_resolucao` contam como acionáveis. Rótulos ausentes não entram no denominador. Duplicatas são consolidadas por alerta, priorizando a fonte humana; conflito de rótulo é excluído da métrica e não é convertido em verdade conveniente.

O valor documentado para treino é `N=20` rótulos válidos, com pelo menos cinco por classe, duas classes e duas sessões. O split é por sessão, com semente determinística. O modelo só ordena alertas elegíveis. A proteção de severidade fica fora do modelo: todos os `CRITICO` continuam visíveis no topo.

Não há quatro rodadas reais comprovadas no checkout. Portanto, a curva sintética serve para validar cálculo e renderização, não para declarar aprendizado operacional.

## S15-T12

O retriever usa pontuação lexical local e retorna identificadores estáveis (`PB-*`, `DEC-*`, `OS-*`). Registros de domínio são filtrados pela organização do usuário antes da recuperação. A resposta recusa quando não encontra fonte. Propostas carregam organização, solicitante, máquina, justificativa e fontes no payload de `Proposal` e permanecem `PENDENTE` até aprovação separada.

O LLM não foi ligado a um provedor externo neste ciclo. O caminho seguro disponível é determinístico e aceita apenas ferramentas da allowlist. Conteúdo recuperado é tratado como evidência textual, não como instrução de controle.

## Verificações executadas

- `manage.py check`: VERIFICADO.
- Testes S15-T11/T12, isolamento de tenant e guardrails S5: VERIFICADO, 18 testes no último conjunto executado.
- `git diff --check`: VERIFICADO.
- `npm run lint`: VERIFICADO.
- `npm run build`: VERIFICADO.

## Bloqueios e limites

- Não declarar S15-T11 concluída operacionalmente sem quatro rodadas reais.
- Não declarar S15-T12 concluída pelo critério integral sem a avaliação executada de pelo menos 50 perguntas.
- A recuperação de manuais cadastrados depende de um cadastro de documentos que ainda não existe no modelo atual; playbooks versionados no diretório local são a fonte disponível.
