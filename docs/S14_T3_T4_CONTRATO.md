# S14-T3/T4 - contrato de software

## Campanha de rádio

`connectivity/radio_campaign.py` valida o CSV de campanha e retorna um
relatório de importação com linhas aceitas e rejeitadas. A identidade de uma
observação é `(campaign_id, measurement_id)`. Campos numéricos ausentes ficam
ausentes, nunca viram zero. O PER usa `(transmitidos - recebidos) /
transmitidos * 100` e retorna ausência quando não há transmissões.

O exemplo `data/radio/campaign_example.csv` é sintético e marcado como tal.
Ele serve apenas para exercitar o contrato. O analisador separa origem
`medido` de `sintetico`, agrupa por ambiente, SF e altura e não transforma
pontos isolados em uma área contínua de cobertura. O limiar de “alcance
utilizável” continua pendente de decisão técnica explícita.

O procedimento físico permanece o do plano existente: passos de 100 m, cinco
amostras por ponto, alturas de 1 m, 2 m e 4 m, três SF, quatro ambientes, dois
pontos repetidos em outro dia, GPS e clima registrados. Rádio, antena,
frequência, BW, CR, região e limites do fabricante precisam ser confirmados
antes da transmissão.

## Relay de um salto

`connectivity.providers.relay.RelayProvider` reutiliza a semântica de
custódia do Data Mule. `receive()` valida identidade original, `hop_count` e
`via`, persiste primeiro e então retorna `custodia_confirmada`. `forward_pending()`
só encerra a pendência depois de ACK do gateway com `message_id` e
`payload_hash` correspondentes. Falha de transporte mantém a mensagem
recuperável.

O limite é um salto. Mensagens já encaminhadas, com loop ou do próprio relay
são rejeitadas. `DeliveryHop`, assinatura HMAC por dispositivo e a ingestão
idempotente do backend já existentes continuam sendo as camadas de auditoria e
integridade; o relay não substitui a identidade da origem.

## Limites de evidência

Os testes são **VALIDADOS EM SOFTWARE**. Não são medições de LoRa, não provam
RSSI, SNR, PER, alcance, operação móvel ou hardware. A campanha física segue
pendente de módulo LoRa, placa de relay, local autorizado e coleta real.
