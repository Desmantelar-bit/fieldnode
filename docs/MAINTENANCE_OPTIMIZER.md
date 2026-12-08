# S16-T6 | Otimizador de janela de manutenção

O contrato canônico usa slots de 30 minutos, horizonte padrão `7 * 48`, duração e PLM como prazo de conclusão, mecânicos elegíveis, janelas de disponibilidade, peças, janelas proibidas e precedências. Ausência de duração, peça ou recurso produz diagnóstico e não agenda fictícia.

O motor local usa OR-Tools CP-SAT `9.15.6755`, um worker e seed zero. A entrada é ordenada e recebe hash. O retorno diferencia `OPTIMAL`, `FEASIBLE`, `INFEASIBLE` e outros status do solver. A API `POST /api/agenda/otimizada/` devolve uma proposta pendente de aprovação humana, nunca uma ordem executada.

O objetivo implementado é custo inteiro de atraso relativo ao início mais `risk_weight * completion_delay`. Os pesos devem vir do cadastro/política; os fixtures dos testes são cenários simulados, não validação operacional. A compatibilidade testada nesta máquina é Windows AMD64; ARM64/Raspberry continua não verificado.
