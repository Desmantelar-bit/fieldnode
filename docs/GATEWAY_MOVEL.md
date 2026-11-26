# Gateway móvel e tempo local

## Estado honesto

Esta fatia prepara o perfil `edge` para um gateway móvel e expõe o contrato
`time.v1`. A configuração é de software e bancada. Não há prova neste
repositório de Raspberry instalado no veículo, RTC físico, hotspot em campo,
UPS ou sincronização Chrony executada em hardware.

## Topologia

```text
máquina -> gateway da frente/veículo -> base -> nuvem
                         ↕              ↕
                    peers configurados por instalação
```

O gateway usa `NODE_ROLE=edge`, `NODE_ID` persistente e o mesmo `DomainChange`,
`HLC` e `ReplicationPeer` de S13-T5/T6. A origem original não é trocada ao
retransmitir. Cada peer mantém seus próprios ACKs/cursor; duplicatas usam a
identidade `(node_id, hlc_l, hlc_c)`.

Para operar em cadeia, cadastre o peer da base em cada banco com
`ReplicationPeer`, injete `FIELDNODE_REPLICATION_KEY` por secret e execute:

```text
python manage.py replicate base-01 --once
```

O comando pode ser repetido após uma interrupção. O hotspot só fornece rede,
não autorização. O operador continua sujeito a autenticação, organização e
permissões locais.

## Perfil móvel

`deploy/edge/mobile.env.example` é um template. O `NODE_ID` deve ser
provisionado uma vez por gateway e sobreviver a reboot, atualização e restart
de container. O overlay `docker-compose.edge.yml` mantém banco local persistente,
frontend, API, MQTT e worker, sem expor MySQL no host.

Alimentação veicular, proteção contra queda, UPS/supercapacitor, temperatura,
vibração e desligamento seguro continuam pendentes de dimensionamento e teste
por pessoa qualificada. Um Raspberry numa mesa não virou caminhão por osmose.

## Tempo local

`GET /api/v1/time` exige autenticação e retorna `contract_version`, `node_id`,
`boot_id`, `reference_time`, `time_source`, `uptime_ms`, `clock_skew_ms` e as
limitações conhecidas. `FIELDNODE_TIME_SOURCE` aceita `rtc`, `gateway`, `ntp` e
`unsynced`; o default é `unsynced`. Declarar `rtc` ou `ntp` só é correto quando
o host tiver essa fonte realmente configurada.

`deploy/edge/chrony.conf` é uma configuração inicial: usa `rtcsync`, fonte NTP,
modo local para servir a rede autorizada e não permite step (`makestep 0 0`).
O RTC efetivo, a rede do hotspot, a deriva e os offsets precisam ser medidos no
hardware instalado. O endpoint não substitui HLC: hora física serve como
referência; HLC ordena mudanças distribuídas.

## Limites e próximos testes

- IMPLEMENTADO: template de identidade móvel, serviço temporal autenticado,
  configuração Chrony versionada e reidratação do HLC pelo maior valor local.
- VERIFICADO: testes de replicação existentes cobrem idempotência, autoridade,
  conflito e preservação de origem em bancada.
- NÃO VERIFICADO: três encontros reais de dois gateways, boot sem internet,
  RTC, slew observado, hotspot, reboot físico e perda de energia.
- PENDENTE: teste de duas entidades editadas offline e convergência em três
  rodadas usando dois bancos/gateways separados.
