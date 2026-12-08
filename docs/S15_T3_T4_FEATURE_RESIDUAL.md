# S15-T3 + S15-T4 · features e resíduo contextual

## S15-T3

`ml/features/spec_v1.json` é o contrato canônico `fieldnode.features.v1`.
Define centralização, estatística populacional, derivada média absoluta, RMS,
pico, fator de crista, curtose de Pearson, janela Hann e bandas FFT. A referência
Python está em `ml/features/features.py`; a implementação C++ correspondente
está em `firmware/lib/features/features_contract.*`.

Os vetores compartilhados ficam em `ml/features/golden/vectors_v1.json`. A
tolerância documentada é `atol=1e-5`, `rtol=1e-4`; energia FFT usa `atol=1e-4`.
O teste nativo usa as mesmas entradas e referências numéricas. Isso demonstra
paridade do algoritmo em software quando o teste nativo é compilado e executado;
não demonstra que um ESP32 físico foi gravado ou medido.

## S15-T4

`ml/models/residual.py` treina dois `HistGradientBoostingRegressor`, p50 e p95,
somente com linhas normais e com separação opcional por `session_id`. O modelo
calcula temperatura esperada, limite superior, resíduo e explicação contextual.

Regime não conhecido ou valor fora das faixas observadas no treino produz
`FORA_DA_DISTRIBUICAO`, e não `ALERTA_RESIDUO`. A calibração é uma etapa separada
em conjunto próprio. p95 sem calibração não é apresentado como cobertura real de
95%.

Não há sessões reais elegíveis neste checkout. Os testes usam fixtures sintéticas
e não constituem desempenho de motor, componente ou campo.
