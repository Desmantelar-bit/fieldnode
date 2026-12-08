# Avaliação de detectores de anomalia

> Estado: **TESTADO COM DADOS SINTÉTICOS**. O manifesto `data/campaign/manifest.json` não contém sessões reais; esta execução valida o protocolo, não o desempenho em máquina real.

## S15-T5 | protocolo

As sessões foram ordenadas por tempo e divididas inteiras em A (treino), B (threshold) e C (teste intocado). Nenhuma janela foi embaralhada entre conjuntos. O treino usa somente rótulos normais de A. ICs são bootstrap por sessão, semente 42, 1000 reamostragens.

- A: `SYNTH-S15-00, SYNTH-S15-01, SYNTH-S15-02`
- B: `SYNTH-S15-03`
- C: `SYNTH-S15-04, SYNTH-S15-05`
- Métricas: PR-AUC, recall@FPR=5%, falsos alarmes/hora, TTD e taxa de sessões detectadas.

| Detector | Estado | PR-AUC | Recall@FPR | FP/h | TTD (s) | IC por sessão |
|---|---|---:|---:|---:|---:|---|
| limiar_fixo | EXECUTADO | 1.0000 | 1.0000 | 0.0000 | 0.0000 | n=2; PR [1.0000, 1.0000] |
| ewma_cusum | EXECUTADO | 0.9942 | 1.0000 | 317.6471 | 0.0000 | n=2; PR [1.0000, 1.0000] |
| isolation_forest_regime | EXECUTADO | 0.9147 | 0.8875 | 151.2605 | 0.0000 | n=2; PR [0.8918, 0.9428] |
| residuo_contextual | EXECUTADO | 1.0000 | 1.0000 | 75.6303 | 0.0000 | n=2; PR [1.0000, 1.0000] |
| autoencoder_1d_conv | BLOQUEADO | N/A | N/A | N/A | N/A | PyTorch não está instalado; challenger não executado |

## D-39 e decisão

No conjunto **sintético**, o maior PR-AUC entre os executados foi `limiar_fixo`. D-39 exige PR-AUC pelo menos igual ao campeão, falsos alarmes não maiores e TTD até 10% maior; empate não autoriza trocar o baseline sem evidência adicional.

O autoencoder é `BLOQUEADO` nesta execução porque PyTorch e ONNX Runtime não estão instalados. Portanto não há paridade ONNX, latência de gateway nem decisão de adoção neural. O baseline determinístico continua sendo o contrato de segurança.

## S15-T6 | estado

- Arquitetura 1D-conv e exportador: implementados em `ml/models/autoencoder.py` e `ml/export_onnx.py`.
- Paridade PyTorch × ONNX: NÃO VERIFICADA, dependências ausentes.
- Benchmark host: NÃO EXECUTADO sem runtime ONNX.
- Benchmark gateway: BLOQUEADO_POR_HARDWARE; nenhum gateway físico foi identificado nesta execução.

## Limitações

Não há sessões reais no manifesto, nem horas reais acumuladas, nem gateway físico disponível. Os dados usados aqui são gerados pelo runner e permanecem explicitamente sintéticos. ICs com duas sessões de teste são largos e exploratórios; não sustentam conclusão sobre operação real.

## Reprodução

```text
make eval
```
