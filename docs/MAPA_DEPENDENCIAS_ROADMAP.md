# Mapa de dependências do roadmap

## Caminho crítico atual

```text
broker/publisher real + identidade
        ↓
integração MQTT observada
        ↓
telemetria persistida e deduplicada
        ↓
evidência de operação de software
        ↓
hardware identificado
        ↓
bancada física
        ↓
campo / cobertura / soak
```

Entrevistas e acesso a máquina formam uma trilha paralela. Não são substitutos da validação técnica e não devem ser usados para afirmar que rádio ou sensor funcionam.

## Dependências por bloco

| Bloco | Depende de | Estado | Próximo desbloqueio |
|---|---|---|---|
| ingestão MQTT | broker, publisher, credencial, topic, payload | software pronto; broker local saudável, mas loopback e externo não observado | HUM-MQTT-01 |
| replicação S13 | identidade de nó, chave, rede e persistência | bancada verificada | rede/gateway alvo |
| PWA offline | build frontend e dispositivo | código presente; build atual bloqueado por fontes | HUM-ENV-01 |
| firmware S8 | placa, sensores, toolchain e alimentação | host-side | HUM-HW-01 + HUM-FIS-01 |
| LoRa S14 | rádio, antena, firmware, gateway e conformidade | stub/bloqueado | HUM-HW-01 |
| entrevistas | participantes e consentimento | zero entrevistas novas confirmadas | HUM-EXT-01 |
| segurança física | placa dedicada, chaves e recuperação | desenho/defer | HUM-SEC-01 |
| release | dependências Python/Node e certificados | parcial | HUM-ENV-01 |

## Ordem recomendada

1. Executar S15-T3 em software: especificação única de features e vetores de teste; S15-T1/T2 continuam bloqueadas por dados/hardware.
2. Fechar `HUM-ENV-01`, repetindo as suítes e o build em ambiente reprodutível.
3. Usar o inventário já confirmado em `HUM-HW-01`; não comprar, transmitir ou prometer LoRa sem novo escopo.
4. Executar apenas os ensaios físicos de `HUM-FIS-01` que a bancada atual suportar e anexar logs.
5. Rodar `HUM-EXT-01` em paralelo, pois entrevistas não dependem do broker.
6. Retomar o MQTT físico somente após bind LAN, endereço atual, ACL e provisionamento estarem confirmados; não usar `192.168.1.100` por memória.

## Dependências que não devem ser confundidas

- Compose local não é gateway embarcado.
- `LoRaStubProvider` não é rádio LoRa.
- `sat_sim` não é serviço satelital.
- teste host-side não é teste de placa.
- ACK de transporte não é persistência na API.
- anomaly score não é probabilidade de falha ou RUL.
- entrevista não é validação estatística de mercado.
