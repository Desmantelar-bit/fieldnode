# Integração MQTT real com publisher ESP/Arduino

## Atualização de 2026-11-27

Os arquivos recebidos em `C:\Users\Usuario\Downloads` foram analisados:

- `fieldnode_receptora_mqtt.cpp` publica em `fieldnode/telemetria`, `fieldnode/status` e assina `fieldnode/comando`.
- `fieldnode_payload.json` é um exemplo válido de estrutura JSON, mas não contém identidade de dispositivo, identidade de mensagem, timestamp ou `vibracao`.
- `fieldnode_emissora.cpp` envia PGNs CAN de teste em 250 kbps, com valores gerados pelo firmware. Isso é uma fonte de bancada, não uma leitura comprovada de veículo.
- `broker.hivemq.com:1883` resolveu DNS e aceitou conexão TCP nesta execução. MQTT, autenticação e publicação não foram executados.

O adaptador `api_tcc/services/mqtt_can_adapter.py` foi implementado e é chamado pelo worker. Ele mapeia `temperaturas.liquido_c` para `temperatura` e `motor.rpm` para `rpm`, mas rejeita o payload quando faltam `message_id`/`id` ou `vibracao`. Inferir vibração seria fabricar um dado de domínio.

## Estado atual

O FieldNode possui:

- worker `api_tcc/management/commands/mqtt_listen.py`;
- tópicos `fieldnode/<device_id>/telemetria` e `fieldnode/<device_id>/status`;
- ACL e credencial por dispositivo;
- rejeição de spoof quando a identidade do payload diverge do tópico;
- persistência via serviço de telemetria e deduplicação por identidade de mensagem;
- `scripts/simular_mqtt.py` para bancada.

**Não verificado:** compilação ESP32 da cópia preparada, publisher em placa, broker externo via MQTT, payload real, conexão autenticada, persistência decorrente desse publisher e deduplicação observada em reenvio real. O ambiente local possui Mosquitto saudável, mas publicado apenas em `127.0.0.1:1884`; isso não prova nem permite conexão da ESP32 pela rede Wi-Fi.

## Incompatibilidades confirmadas

| Item | Publisher recebido | Contrato FieldNode | Resultado |
|---|---|---|---|
| Topic de telemetria | `fieldnode/telemetria` | `fieldnode/<device_id>/telemetria` | incompatível; não chega ao subscription atual |
| Topic de status | `fieldnode/status` | `fieldnode/<device_id>/status` | incompatível |
| Autenticação | `mqtt.connect` sem usuário/senha | ACL exige credencial do worker/dispositivo | incompatível com o broker local |
| Identidade | `MQTT_CLIENT` fixo no código | `device_id` autenticado por topic e credencial | precisa ser provisionada |
| Idempotência | não há `message_id` nem `id` | `(device_id, message_id)` | reenvio não pode ser aceito como idempotente |
| Telemetria mínima | temperatura aninhada, RPM aninhado, sem vibração | `maquina_id`, `temperatura`, `vibracao` | adapter rejeita até o publisher enviar vibração |
| Segurança de transporte | TCP sem TLS no HiveMQ público | credencial e ACL locais; TLS ainda não aplicado ao firmware | adequado somente como ensaio controlado, não produção |

O caminho seguro é alterar o firmware externo para publicar em topic escopado e incluir `device_id`, `maquina_id`, `message_id`, `schema_version`, `timestamp`/fonte temporal e `vibracao`. A cópia de trabalho `fieldnode_receptora_mqtt.cpp` foi preparada com topics escopados, metadados e autenticação configurável. O arquivo original em Downloads não foi sobrescrito; a vibração continua ausente porque não há sensor disponível. A compilação ESP32 ficou bloqueada por `HTTPClientError` ao instalar a plataforma PlatformIO.

## Dados necessários da proprietária

Enviar por canal seguro, sem colocar senha no Git:

1. hostname/IP do broker;
2. porta e TLS, se houver;
3. nome exato do topic;
4. `device_id` usado pelo publisher;
5. payload real com segredos removidos;
6. frequência de publicação;
7. versão do firmware e tipo de placa;
8. método de autenticação. A senha deve ser fornecida somente por mecanismo seguro e temporário.

Se o publisher já usa o contrato `fieldnode/<device_id>/telemetria`, não criar outro topic nem outro pipeline.

### Ação humana mínima para MQTT local

Em uma sessão autorizada, escolher uma interface LAN e um bind/porta acessíveis pela ESP32, registrar o IPv4 atual do host e configurar o firmware com esse endereço. Conferir também ACL, credencial e firewall. Não reutilizar `192.168.1.100` sem confirmar que ainda é o endereço do host. O teste local atual não altera essas configurações.

## Procedimento

1. Confirmar que o broker é acessível a partir do host/ambiente onde o worker roda.
2. Provisionar ou confirmar uma credencial individual, sem reutilizar a credencial global.
3. Configurar o worker com `MQTT_BROKER`, `MQTT_PORT`, `MQTT_WORKER_USERNAME` e `MQTT_WORKER_PASSWORD_FILE` no ambiente apropriado.
4. Iniciar `mqtt_listen` e registrar timestamp de conexão.
5. Publicar uma mensagem real com `message_id` único.
6. Confirmar nos logs o topic aceito, `device_id`, `message_id` e resultado de ingestão.
7. Confirmar a leitura persistida pelo endpoint/consulta operacional disponível, sem expor credenciais.
8. Reenviar o mesmo `message_id` e confirmar deduplicação.
9. Enviar uma mensagem com identidade divergente apenas em ambiente controlado e confirmar rejeição/registro `MQTT_SPOOF`.
10. Guardar log bruto, horário, versão do firmware, broker, topic e resultado em `docs/evidence/`.

Para o publisher recebido, o ensaio só pode começar depois de corrigir topic, credencial, identidade de mensagem e vibração. Não publicar o JSON atual no topic raiz esperando que o worker o aceite.

## Critério de aceite

Só marcar a integração como verificada quando houver evidência dos quatro pontos: publisher enviando, broker acessível, worker aceitando o payload e leitura persistida sem duplicata indevida. A existência do código ou do simulador não fecha este critério.

## Segurança

- não publicar senha, token ou arquivo de segredo;
- não abrir o broker para a internet apenas para facilitar o ensaio;
- manter ACL por dispositivo;
- revogar a credencial depois do teste se ela for temporária;
- registrar falha sem anexar payload sensível completo.
