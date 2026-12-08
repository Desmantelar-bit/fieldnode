# S15-T15 + S15-T16

## Estado em 08/12/2026

### S15-T15 · IA offline

**VALIDADO EM SOFTWARE**, com dados sintéticos identificados e base SQLite
temporária. O runner é `scripts/ia_offline.py` e executa oito cenários com
asserts, preservando cada execução separadamente.

Comando executado:

```powershell
.\venv\Scripts\python.exe scripts\ia_offline.py --runs 3
```

Resultado observado: **3/3 PASS**. O log estruturado está em
`docs/evidence/s15/S15-T15_ia_offline.json`.

| Cenário | Resultado |
| --- | --- |
| WAN indisponível | PASS, bloqueio somente no processo |
| 200 leituras novas | PASS, 200 persistidas e replay sem duplicação |
| Inferência local | PASS, score, explicação e prescrição produzidos por artefato local |
| Copiloto | PASS, template offline |
| Modelo removido | PASS, `modelo_ausente` e fallback indisponível explícito |
| Modelo corrompido | PASS, `modelo_invalido` e fallback seguro |
| Janela curta | PASS, `dados_insuficientes` |
| Reboot de processo | PASS, leituras e hash do modelo preservados |

Limites: o runner prova o fluxo local em software. As leituras são sintéticas,
o reboot é de processo e não de ESP32, e a execução registrou aviso de
compatibilidade do scikit-learn ao carregar o artefato local existente. Isso
precisa ser resolvido antes de tratar o resultado como homologação de modelo.

### S15-T16 · assinatura acústica

**IMPLEMENTADO / VALIDADO COM DADOS SINTÉTICOS**, limitado ao extrator
matemático. `ml/features/audio.py` calcula RMS, pico, crest, envelope,
centroide, frequência dominante e energia por bandas. O módulo de firmware em
`firmware/lib/audio_features/` calcula estatísticas em RAM e não serializa
áudio bruto.

Privacidade: a interface transmite somente features numéricas. O buffer de
amostras deve ser temporário e descartado após o cálculo; não há gravação,
transcrição ou reconhecimento de fala.

**ADOÇÃO: BLOQUEADA POR HARDWARE E DADOS.** Não há evidência nesta execução de
microfone I2S instalado, rig seguro ou dados físicos separados por sessão.
Portanto não há tabela de ablação nem ganho de diagnóstico demonstrado. O
critério correto ainda é comparar baseline vibração + temperatura contra o
modelo com acústica, usando PR-AUC, recall em FPR fixo, falsos alarmes/hora,
latência e custo computacional.
