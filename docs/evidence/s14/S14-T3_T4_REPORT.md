# S14-T3/T4 - operação long range

## S14-T3

Implementado um contrato executável de medições em
`connectivity/radio_campaign.py`, com validação de cabeçalhos, tipos, faixas,
identidade da campanha, duplicatas, procedência e contagens de pacotes. A
análise separa medições sintéticas e medidas, agrupa por ambiente, SF e altura,
calcula PER por ponto e mantém o alcance utilizável pendente de um limiar
aprovado. O exemplo em `data/radio/campaign_example.csv` é explicitamente
sintético.

O mapa não foi duplicado: o contrato já entrega origem, destino, ambiente,
distância e métricas para futura integração com a camada geográfica existente.
Não há campanha física, GPS de campanha, RSSI, SNR ou alcance medidos neste
checkout.

## S14-T4

Implementado `connectivity.providers.relay.RelayProvider`, reutilizando a
semântica existente de outbox/Data Mule: a mensagem original é validada,
persistida antes do ACK de custódia, e só é encerrada após ACK do gateway com
`message_id` e `payload_hash` correspondentes. Mensagens pendentes são
recuperáveis após erro de transporte; o limite arquitetural é um salto e loops
ou mensagens já encaminhadas são rejeitados.

`DeliveryHop`, `LeituraTelemetria.via`, HMAC por dispositivo e a integração
Django já existiam e foram preservados. O provider foi coberto em software por
custódia, gateway indisponível, duplicata, ACK e limite de salto.

## Estado honesto

Os testes são **VALIDADOS EM SOFTWARE**. Não comprovam LoRa, ESP32, relay em
movimento, alcance, RSSI, SNR, PER físico, dois relays em hardware ou operação
rural. A integração física continua dependente de módulo LoRa, placa de relay,
antena, frequência/região autorizadas e campanha executada por operador.
