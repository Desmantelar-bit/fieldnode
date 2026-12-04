# S14-T10 | Contrato de energia

Status: **IMPLEMENTADO EM SOFTWARE; NÃO MEDIDO FISICAMENTE**.

Este contrato separa cálculo, aquisição e origem. A ausência de INA219, bateria
caracterizada ou fonte autônoma não é convertida em consumo zero.

## Estados

O registro aceita `BOOT`, `IDLE`, `ACTIVE`, `SENSOR_SAMPLING`, `CAN_RECEIVE`,
`WIFI_CONNECTING`, `WIFI_CONNECTED`, `MQTT_TRANSMITTING`,
`RADIO_TRANSMITTING`, `STORAGE_WRITE`, `DEEP_SLEEP`, `RECOVERY` e `ERROR`.
O firmware atual tem Wi-Fi/MQTT, sensores e armazenamento local, mas não há
evidência de medição física nem de deep sleep/wake-up validados.

Cada amostra deve carregar tensão, corrente, potência derivada, duração,
estado, origem, qualidade, instrumento e referência temporal. `UNKNOWN`,
`MISSING`, `INVALID` e `SENSOR_DISCONNECTED` permanecem explícitos.

## Fórmulas e unidades

`P_W = V_V × I_A` e `E_Wh = P_W × duração_s / 3600`.

`I_média = Σ(I_A × duração_s) / Σ duração_s`, somente para amostras válidas.

`T_horas = capacidade_Ah × tensão_nominal_V × eficiência / P_média_W`.

A autonomia é teórica. Capacidade utilizável, perdas, margem, envelhecimento,
temperatura, regulador e periféricos devem ser parâmetros configurados com
origem identificada, não constantes inventadas.

## Instrumentação

O repositório não comprova INA219 disponível. Existe uma interface de aquisição
em `firmware/lib/power/power.h` e um cálculo independente do driver. A compra,
ligação, modelo, faixa, precisão e ensaio do instrumento continuam pendentes.

## Critérios de medição

Uma campanha física deve registrar média, pico, duração do pico, tensão mínima,
reinicializações e quedas. Uma média aceitável não aprova sozinha a fonte.
O módulo Python `scripts/energy.py` detecta risco de pico contra um limite
fornecido, sem recomendar componente específico.

## Classificação atual

| Item | Classificação | Evidência |
|---|---|---|
| Fórmulas e validações | VALIDADO EM SOFTWARE | `scripts/energy.py` e testes |
| Interface de aquisição | IMPLEMENTADO | `firmware/lib/power/` |
| Driver INA219 | BLOQUEADO POR HARDWARE | instrumento não confirmado |
| Corrente/tensão reais | NÃO MEDIDO | nenhum ensaio físico registrado |
| Autonomia | ESTIMADA somente quando parâmetros forem fornecidos | não é autonomia real |
| Deep sleep e wake-up | BLOQUEADO POR HARDWARE/ENSAIO | não demonstrado |
