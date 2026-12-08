# S15-T2 · rig de falhas controladas

O checkout implementa um harness sintético reproduzível para quatro cenários:
desbalanceamento representado por dados, variação térmica simulada, sensor
degradado e degradação progressiva. Os resultados são sempre `SIMULATED`.

O harness registra seed, versão do cenário, baseline configurável, marcadores,
hash da configuração e comparação numérica de features. “Tempo até limite” é
experimental e não representa vida útil restante.

Um rig físico depende de motor, sensores, proteção elétrica/térmica, avaliação de
riscos e supervisão de profissional qualificado. Este documento não é um
procedimento para criar condições perigosas e não declara validação física.
