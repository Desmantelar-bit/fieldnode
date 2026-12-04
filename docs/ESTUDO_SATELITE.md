# S14-T7 - estudo satelital e gate D-37

**Atualizado em:** 2026-12-03  
**Estado:** `BLOQUEADA_POR_COMPRA`

Este documento separa fato publicado, cotação e medição. Nenhum preço ou
latência foi inventado. A decisão de compra continua humana.

## Comparativo inicial

| Candidato | Evidência pública atual | O que ainda precisa ser confirmado antes da compra |
| --- | --- | --- |
| Globalstar ST150M/RM200M | A página brasileira lista módulos IoT, kit de desenvolvimento e contato comercial; há referência a comunicação bidirecional no RM200M. [catálogo](https://www.globalstar.com/pt-br/catalog) [RM200M](https://www.globalstar.com/getmedia/bd745567-f1d5-42c0-b64c-a0646a4faeb2/rm200m-sales-sheet-pt.pdf) | cobertura no ponto rural, preço do kit, plano/mensagem, MTU efetivo, consumo TX/RX, API/AT, prazo e homologação Anatel |
| Skylo NB-NTN | A documentação pública descreve NB-NTN, MTU de 256 bytes em um perfil e exige conformidade regulatória por país; a lista de dispositivos inclui módulos compatíveis. [documentação](https://www.skylo.tech/knowledge-base/enabling-global-connectivity-skylo-ntn-connectivity) [conformidade](https://www.skylo.tech/knowledge-base/device-conformance-document) | disponibilidade comercial no Brasil, operadora/plano, módulo e antena aprovados, cobertura no ponto, custos, firmware e integração |
| Iridium SBD | A Iridium descreve serviço de mensagens curtas bidirecionais para unidades de telemetria. [referência corporativa](https://investor.iridium.com/2025-07-24-Iridium-Announces-Second-Quarter-2025-Results-Updates-Full-Year-Outlook?asPDF=1) | modem/módulo atual, cobertura e distribuidor no Brasil, preço, tamanho permitido, API/AT, energia e prazo |

## Checklist de compra e ensaio

| Critério | Registro exigido | Estado |
| --- | --- | --- |
| Cobertura no Brasil rural | mapa oficial + coordenada do ensaio | não verificado |
| Tamanho da mensagem | bytes efetivos e se o quadro compacto cabe | não verificado |
| Latência | 20 mensagens A, horários diferentes, CSV, p50/p95 | não medido |
| Preço | cotação datada de modem, plano e mensagem | pendente de cotação |
| Consumo | medição de pico TX/RX e alimentação | não medido |
| Antena | tipo, cabo, visada e instalação | pendente de kit |
| ANATEL | modelo e situação de homologação aplicável | pendente de modelo |
| Integração | comandos AT, API/webhook e entrega | pendente de fornecedor |
| Prazo | disponibilidade e lead time | pendente de cotação |

## Gate D-37

Não há autorização de compra, modem recebido, credencial de serviço ou
latência de satélite neste checkout. Até que o gate seja aprovado, OFF-14
continua dependente dos enlaces LoRa, relay e BLE previstos no plano.

Quando o modem chegar, registrar foto da instalação, modelo/IMEI, firmware,
antena, coordenada aproximada, alimentação, horário UTC, sequência, envio,
ACK, latência fim a fim e custo. O ensaio deve preservar a mesma identidade
`(device_id, sequence_number)` durante retries.

