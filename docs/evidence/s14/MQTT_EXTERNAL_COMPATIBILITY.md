# S14 · Compatibilidade do publisher MQTT externo

**Data:** 2026-11-27
**Fontes analisadas:** `C:\Users\Usuario\Downloads\fieldnode_receptora_mqtt.cpp`, `fieldnode_emissora.cpp` e `fieldnode_payload.json`.

## Evidência de software

- A receptora usa ESP32, MCP2515, SPI `18,19,23,5`, CAN 250 kbps e cristal declarado de 8 MHz.
- A emissora usa os mesmos parâmetros e gera PGNs CAN de teste. O código não prova conexão a uma ECU real.
- A receptora calcula PGNs, agrega campos e publica JSON com buffer MQTT de 1024 bytes.
- O JSON de referência tem temperatura líquida, RPM, pressão, níveis e contadores, mas não tem vibração, `device_id`, `maquina_id`, `message_id`, `schema_version` ou timestamp.

## Compatibilidade MQTT

O broker informado resolveu DNS e aceitou TCP em `broker.hivemq.com:1883` nesta execução. Não houve login, publicação, assinatura, ingestão ou persistência observada. Portanto o estado é **ACESSÍVEL EM TCP, INTEGRAÇÃO MQTT NÃO VALIDADA**.
  
O topic raiz do publisher não é aceito pelo worker FieldNode. O ACL local também não concede publicação anônima nem acesso ao topic raiz. A conexão MQTT da receptora não envia credenciais.

## Estado do ambiente local em 2026-12-03

- IPv4 Wi-Fi observado no host: `10.91.195.46`.
- O Compose está saudável e o endpoint local `/api/health/` respondeu `200`.
- O Mosquitto está publicado como `127.0.0.1:1884->1883`, conforme `docker compose ps`.
- O listener não está exposto no IPv4 da interface Wi-Fi: o teste TCP para `10.91.195.46:1884` falhou.
- Não foram alterados bind do Docker, firewall, roteador ou broker.

Isso explica por que um cliente na ESP32 não pode ser considerado conectado ao broker local: `localhost` e `127.0.0.1` apontam para o próprio host, não para a máquina vista pela placa. A porta `1884` também não é a porta `1883` informada pela bancada. O estado continua **broker local saudável, acessibilidade LAN da ESP32 não comprovada e atualmente bloqueada pelo bind local**.

## Correção preparada no repositório

`api_tcc/services/mqtt_can_adapter.py` e os testes `api_tcc/tests/test_mqtt_can_adapter.py` foram adicionados. O listener chama o adapter somente depois da validação do topic e da credencial.

A cópia de trabalho `fieldnode_receptora_mqtt.cpp` também foi ajustada para:

- montar topics escopados por `FIELDNODE_DEVICE_ID`;
- incluir `device_id`, `maquina_id`, `message_id`, `sequence_number`, `schema_version`, `time_source` e `uptime_ms`;
- suportar autenticação MQTT por configuração sem armazenar segredo no arquivo;
- validar o tamanho do JSON antes da publicação.

O arquivo original em `C:\Users\Usuario\Downloads` não foi sobrescrito. A tentativa de compilação da cópia com PlatformIO foi bloqueada antes da compilação porque o Core tentou instalar `espressif32@6.6.0` e terminou com `HTTPClientError`. O firmware não foi gravado em placa.

## Limite de isolamento

O listener valida o formato do topic, a credencial ativa do dispositivo e a igualdade entre `device_id` declarado e `device_id` autenticado. Isso impede o spoof básico de identidade no canal MQTT. A `DeviceCredential` atual, porém, não possui vínculo com `Organization`, e a resolução de `Machine` por `external_code` é global. Portanto, esta integração não deve ser apresentada como autorização MQTT por tenant. O adapter não cria um bypass novo, mas também não fecha esse vínculo organizacional que ainda não existe no contrato.

O adapter:

1. mapeia `temperaturas.liquido_c` para `temperatura`;
2. mapeia `motor.rpm` para `rpm`;
3. usa o `device_id` do topic autenticado como identidade de transporte;
4. exige `message_id` ou `id` explícito;
5. exige `vibracao` ou `vibracao_g` explícita;
6. rejeita o payload sem inventar campos.

## Estado por etapa

| Etapa | Estado | Evidência |
|---|---|---|
| Compilação ESP32 | não verificada | PlatformIO bloqueado por `HTTPError` ao baixar `espressif32@6.6.0` |
| Provisionamento | não executado | nenhum ID ou segredo real configurado |
| Gravação | não executada | nenhuma placa gravada |
| Conexão MQTT | não executada | somente DNS e TCP em `broker.hivemq.com:1883` |
| Publicação | preparada em código | cópia raiz com topic escopado e metadados |
| Ingestão/persistência | bloqueadas | falta vibração real e ensaio externo |
| Deduplicação | implementada no backend | testes locais; publisher real ainda não reenviado |

### Etapas da evidência fornecida pela bancada

| Etapa | Estado | Observação |
|---|---|---|
| Firmware ESP32 usado na bancada | não associado ao build atual | log/fotos fornecidos sem hash ou versão comprovável |
| Wi-Fi da ESP32 | não comprovado no workspace | o relato informa falha posterior de MQTT |
| Broker iniciado no computador | verificado localmente | Compose saudável; health `200` |
| TCP host → broker | verificado apenas localmente | listener em loopback `127.0.0.1:1884` |
| TCP ESP32 → broker | não verificado | bind atual não alcança a interface Wi-Fi |
| MQTT ESP32 → broker | não comprovado | estado `-2` informado no log |
| Publicação recebida | não comprovada | nenhum `mosquitto_sub` associado à ESP32 |
| Ingestão/persistência/dedupe | não executadas com ESP32 | testes locais permanecem válidos somente para software |

## Pendência do firmware externo

Antes do ensaio, a proprietária precisa atualizar o publisher para:

```text
fieldnode/<device_id>/telemetria
fieldnode/<device_id>/status
fieldnode/<device_id>/comando
```

e incluir no JSON, com valores realmente disponíveis:

```json
{
  "device_id": "<id provisionado>",
  "maquina_id": "<máquina>",
  "message_id": "<id único por publicação>",
  "schema_version": "1.2",
  "vibracao": 0.0,
  "timestamp": "<fonte temporal explícita>"
}
```

O valor `vibracao` acima é apenas o nome do campo; `0.0` não deve ser enviado como dado real sem medição. A senha MQTT deve ser provisionada fora do código versionado e fora do Git. A cópia de trabalho atual declara `vibracao_disponivel=false` e, por isso, não fecha a ingestão do contrato atual.

## Classificação

`IMPLEMENTADA EM SOFTWARE, NÃO VALIDADA NO BROKER OU HARDWARE EXTERNO.` O publisher recebido está preparado como fonte de bancada, mas não satisfaz ainda o contrato de identidade, topic, autenticação e vibração do FieldNode.
