# S14-T1 - Cobertura e SLA de latência por classe e enlace

**Data da auditoria:** 2026-11-26
**Estado:** contrato documental concluído; medições físicas não executadas

## 1. Escopo e regra de evidência

Este documento define o que será medido na Semana 14. As metas abaixo são
hipóteses de projeto, não resultados e não compromissos comerciais.

O FieldNode continua registrando e preservando o evento localmente quando não
há conectividade. Um ACK de rádio confirma, no máximo, uma etapa do transporte;
ele não prova persistência no gateway, aceitação pela API ou entrega ao operador.

Estados usados neste documento:

- `NÃO MEDIDO`: não há campanha executada com dados suficientes.
- `EM TESTE`: campanha em execução, ainda sem resultado publicável.
- `VALIDADO EM BANCADA`: teste controlado com hardware identificado.
- `VALIDADO EM HOST`: teste executado em host, sem prova de rádio físico.
- `VALIDADO EM CAMPO`: ensaio externo documentado, com cenário e equipamento identificados.
- `REPROVADO`: critério não atingido.
- `BLOQUEADO`: depende de equipamento, autorização, documentação ou condição externa.

Nenhuma linha pode ser promovida para `VALIDADO EM CAMPO` por simulação,
compilação, teste unitário ou recepção em software.

## 2. Marcos de entrega

| Marco | Definição | Registro obrigatório |
| --- | --- | --- |
| Detecção local | O nó identifica ou registra o evento | `event_time`, classe e origem |
| Persistência local | O evento está protegido na outbox | `message_id`, sequência, hash e estado |
| Disponível para transporte | O evento pode ser selecionado pela política | classe e timestamp de entrada |
| Transmissão | O transporte inicia o envio | tentativa, enlace e timestamp |
| Recepção | O destinatário recebe o quadro/pacote | resultado de integridade e RSSI/SNR, se disponível |
| ACK de transporte | O remetente recebe confirmação correlacionada | identidade, sequência, hash e status |
| Persistência no destino | O destino grava o evento | confirmação de storage ou resposta da API |
| Reconhecimento de aplicação | A aplicação aceita o evento | resposta de contrato, sem confundir com ACK de rádio |
| Entrega ao operador | O evento fica acessível na interface | timestamp observado pelo operador |

As latências devem ser publicadas por intervalo entre marcos, não apenas como
um número agregado. `p50` é a mediana, `p95` é o valor abaixo do qual ficam
95% das amostras e `p99` o equivalente para 99%. Percentis só podem ser
comparados quando classe, enlace, cenário, versão e janela de coleta forem
compatíveis.

## 3. Classes de evento e comportamento

A classificação existente em `contracts/severity.v1.json` é preservada:

| Classe | Regra atual | Prioridade | Comportamento offline | ACK e falha |
| --- | --- | --- | --- | --- |
| A | `severidade == CRITICO` | Máxima | Persistir localmente e tentar o primeiro enlace elegível | ACK correlacionado; sem ACK, manter pendente e registrar erro |
| B | `ATENCAO`, evidência não boa ou dado atrasado | Alta | Preservar para envio oportunista ou em lote | ACK quando o enlace suportar; não descartar automaticamente |
| C | Demais leituras e agregados | Normal | Preservar conforme política de retenção e agregação | Entrega eventual; duplicata não pode gerar efeito lógico duplicado |

Os contratos de sincronização existentes definem entrega pelo menos uma vez e
deduplicação no servidor por `(device_id, message_id)`. Isso permanece válido
para LoRa, relay, BLE, mule e outros transportes.

## 4. Metas de projeto por enlace

| Classe | Enlace | Meta inicial | Início da medição | Fim da medição | Estado atual | Evidência esperada |
| --- | --- | --- | --- | --- | --- | --- |
| A | Alarme local | Registro imediato, sem rede | detecção local | persistência na outbox | `VALIDADO EM HOST` | log local e teste de outbox |
| A | LoRa até gateway ou relay acessível | p95 ≤ 30 s | disponibilidade para transporte | persistência no destinatário | `BLOQUEADO` | hardware identificado, log do rádio, gateway e ACK |
| A | BLE via celular do operador | ≤ 5 min após encontro elegível | evento disponível para encontro | persistência no celular ou destino | `BLOQUEADO` | log do encontro, lote, horário e ACK |
| A | Satélite | definir após estudo do modem | a definir | a definir | `BLOQUEADO` | modelo, plano, janela e campanha medida |
| B | LoRa ou relay em lote | ≤ 15 min sob enlace válido | primeiro envio do lote | persistência no destino | `BLOQUEADO` | campanha por lote e métricas de fila |
| B/C | Mule físico | próximo encontro elegível | custódia no mule | ACK do destino | `BLOQUEADO` | registro de custódia, encontro e entrega |
| C | Enlace de menor custo energético | ≤ 24 h quando houver oportunidade | evento elegível | persistência no destino | `NÃO MEDIDO` | janela, oportunidade e backlog |

As metas só são válidas quando o equipamento, a configuração, a região, a
antena, o cenário e a oportunidade de conectividade estiverem registrados.
Indisponibilidade do enlace, falta de energia, ausência do mule ou falha de
hardware suspendem a expectativa de entrega e devem aparecer como estado do
ensaio, não como perda silenciosa.

## 5. Métricas mínimas

Cada campanha deve registrar:

- mensagens transmitidas, recebidas, válidas, inválidas, duplicadas, confirmadas e pendentes;
- latência de transporte, entrega ao gateway, sincronização e fim a fim;
- tempo em fila, tempo de custódia, número de tentativas e backoff;
- PER com denominador explícito: `perdas / mensagens transmitidas`, separado da entrega após retry;
- classe, enlace, cenário, distância, obstrução, orientação e oportunidade de encontro;
- hardware, antena, firmware, biblioteca, versão do protocolo e data;
- falhas definitivas, reinícios, backlog máximo e condição de energia;
- evidência bruta, sem editar logs para remover falhas.

Resultados com amostra insuficiente devem ser classificados como preliminares.
Uma campanha de bancada não autoriza extrapolação para campo ou para 14 dias.

## 6. Auditoria do checkout em 2026-11-26

| Capacidade | Evidência encontrada | Classificação |
| --- | --- | --- |
| Quadro compacto | `connectivity/codec_compact.py`, 28 bytes, versão 1 e CRC-16/CCITT-FALSE | testado em software |
| Classes A/B/C | `contracts/severity.v1.json`, fixtures e `connectivity/policy.py` | implementado em software |
| Outbox e custódia | `firmware/lib/outbox`, simuladores e `docs/SYNC_PROTOCOL_V1.md` | parcial, sem ensaio físico |
| ACK e deduplicação | `connectivity/manager.py` e contrato de sincronização | testado em software; entrega pelo menos uma vez |
| Provider LoRa | `connectivity/providers/lora_stub.py` | stub, rádio não implementado |
| Firmware LoRa | nenhum módulo LoRa identificado no checkout | inexistente neste estado |
| Hardware LoRa | nenhum equipamento identificado nos artefatos auditados | bloqueado |
| PER, RSSI, SNR e alcance | nenhum resultado físico versionado | não medido |
| Soak de 14 dias | nenhuma evidência física encontrada nesta auditoria | não medido |

## 7. Decisões e pendências

1. S14-T1 fecha como contrato documental, com as metas explicitamente marcadas como hipóteses.
2. S14-T2 não pode ser declarada concluída neste checkout: falta hardware identificado, firmware LoRa, integração do receptor e campanha de bancada.
3. O próximo passo executável é identificar placas, rádios, antenas, biblioteca, pinagem, região e documentação de conformidade antes de qualquer transmissão radiada.
4. Não alterar o quadro de 28 bytes nem criar um segundo contrato de prioridade, timestamp ou deduplicação.
5. O provider LoRa só deve sair do stub depois que o transporte físico e o caminho do gateway forem definidos e testáveis.

## 8. Status

**S14-T1: CONCLUÍDA COM PENDÊNCIAS.** O requisito mensurável e o método de
medição foram documentados e alinhados aos contratos existentes. A validação
física de LoRa, cobertura, latência, autonomia e soak continua pendente.

**S14-T2: BLOQUEADA.** O repositório possui o quadro compacto e as fronteiras
de integração, mas não possui rádio LoRa funcional nem hardware identificado.
