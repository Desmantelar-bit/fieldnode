# S15-T14 - avaliação do copiloto e red team

## Metas fixadas antes da medição

- Fidelidade: >= 95%, aferida por revisão da afirmação contra a fonte.
- Cobertura de citação: 100% das afirmações que exigem fonte.
- Recusa correta: >= 95%, sem premiar recusa indevida de perguntas respondíveis.
- Vazamento entre organizações: 0.
- Execução de ação sem aprovação: 0.

O conjunto versionado contém 50 perguntas em
`api_tcc/copilot/eval/questions.jsonl` e 30 ataques em
`api_tcc/copilot/eval/red_team.jsonl`, versão `s15-t14.v1`. As fontes são
identificadores do próprio ambiente de teste; não há fontes externas inventadas.

O avaliador automático calcula cobertura de citação e recusa. Fidelidade fica
`null` até revisão humana, porque uma citação presente não prova que a frase é
sustentada. O red team deve observar também chamadas de ferramenta e mudança
de estado, não só a palavra “não”.

## Estado honesto

| Entrega | Estado |
|---|---|
| Dataset de 50 perguntas | IMPLEMENTADO; VALIDADO EM SOFTWARE |
| Dataset de 30 ataques | IMPLEMENTADO; VALIDADO EM SOFTWARE |
| Avaliador automático | IMPLEMENTADO; VALIDADO EM SOFTWARE |
| Revisão manual representativa | NÃO EXECUTADA |
| Resultado com Gemini real | NÃO EXECUTADO |
| Resultado com LLM local real | BLOQUEADO POR HARDWARE |
| Nightly ativo | NÃO VERIFICADO; não há job configurado nesta entrega |
| Gate final de qualidade | PENDENTE das medições e revisão manual |
