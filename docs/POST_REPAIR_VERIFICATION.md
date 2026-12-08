# S16-T5 | Verificação pós-reparo

`reevaluation.py` avalia apenas uma regra explícita e versionada. Quando a prescrição possui um critério estruturado, ele vem do snapshot salvo em `Prescription.payload`; a política atual da organização não reinterpreta uma manutenção histórica.

O resultado da telemetria é separado de `resultado_informado`, que registra pessoa, horário e observação. Sem leituras suficientes, tempo confiável, origem conhecida ou regra avaliável, o resultado é `DADOS_INSUFICIENTES`. `SINTOMA_CESSOU` significa apenas que o critério observado foi satisfeito; não prova saúde total da máquina.

O endpoint `POST /api/workorders/<id>/reevaluate/` executa a avaliação e aceita relato humano separado. Dados simulados continuam identificados como simulados.
