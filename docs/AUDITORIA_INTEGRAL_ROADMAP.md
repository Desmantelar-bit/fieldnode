 # Auditoria integral do roadmap antes da Semana 14

**Data da auditoria:** 2026-11-26 (America/Sao_Paulo)
**Checkout:** `main`, HEAD `8198b402`
**Escopo:** tarefas S0 a S13 do `FIELDNODE_LEVIATA_ROADMAP_V5.md`, incluindo código, testes, documentação, infraestrutura e evidências disponíveis.

**Atualização:** 2026-12-03. A evidência CAN fornecida para a bancada de 27/11/2026 foi incorporada como CAN validado em bancada com dados simulados. O MQTT da ESP32 continua não validado; o broker local atual está preso a loopback.

## Resumo executivo

O FieldNode tem um núcleo de software bem mais avançado do que a validação física permite afirmar. O backend, o worker MQTT, a replicação, os contratos de telemetria, o Compose e partes do edge possuem implementação e evidência de bancada. Isso não equivale a operação em máquina agrícola, rádio LoRa, gateway físico, entrevista comercial ou piloto.

**Estado geral:** `IMPLEMENTADO EM SOFTWARE/BANCADA, COM PENDÊNCIAS EXTERNAS E DE VALIDAÇÃO`.

O próximo passo não é reescrever arquitetura. É avançar na próxima fatia de software do roadmap, mantendo MQTT físico, gateway, sensores e entrevistas como trilhas separadas até haver rede, provisionamento e evidência correspondente.

## Método e limites

- O roadmap foi confrontado por tarefa e por semana com relatórios em `docs/evidence/`, código, testes, Compose e documentação de claims.
- A classificação usada aqui é conservadora: implementação não prova integração; simulador não prova hardware; teste unitário não prova campo.
- Nenhum segredo foi reproduzido. Alterações locais existentes foram preservadas.
- Não foram feitos commit, push, reset, limpeza destrutiva, migration aplicada, compra, contato externo ou teste físico.

## Verificações desta rodada

| Verificação | Resultado |
|---|---|
| `venv\Scripts\python.exe manage.py check` | VERIFICADO, sem issues |
| `venv\Scripts\python.exe -m pytest -q` | VERIFICADO, exit 0 após instalar `requirements-dev.txt` |
| `venv\Scripts\python.exe manage.py test` | rodada anterior: 534 testes, 1 falha corrigida nesta rodada e 1 erro por pytest ausente; o ambiente foi corrigido, mas o runner Django completo não foi repetido |
| `git diff --check` | VERIFICADO |
| Docker Engine | VERIFICADO, servidor 29.4.3 |
| `docker compose ps` | VERIFICADO: db, web, worker, frontend e mosquitto ativos; db/web saudáveis |
| `GET http://localhost:8000/api/health/` | VERIFICADO: `status=ok`, `database=ok` |
| `npm run lint` | VERIFICADO, exit 0 |
| `NODE_OPTIONS=--use-system-ca npm run build` | VERIFICADO, compilação, lint, typecheck e 17 páginas geradas |
| hardware, rádio, campo e broker externo | NÃO EXECUTADOS |
| `manage.py test` focado em adapter MQTT e fronteira de identidade | VERIFICADO, 10 testes OK |
| DNS/TCP `broker.hivemq.com:1883` | VERIFICADO em TCP; MQTT, autenticação e publicação não executados |
| CAN da bancada informada em 27/11/2026 | VERIFICADO como bancada simulada: 81 pacotes, 0 PGNs desconhecidos, último PGN 61443 |
| Broker local em 2026-12-03 | VERIFICADO localmente; Compose saudável, bind `127.0.0.1:1884`, inacessível pela interface Wi-Fi observada |

## Auditoria por semana

| Semana | Estado real consolidado | Evidência principal | Classificação dominante |
|---|---|---|---|
| S0 | higiene, claims e contratos-base presentes; baseline histórico contém limites | `README.md`, `docs/CLAIMS_VS_CODE.md` | CONCLUÍDA COM PENDÊNCIAS |
| S1 | contratos de severidade, tempo, ACK, ingestão e golden files existem; parte da validação visual/build depende do ambiente | `docs/evidence/s1/` | IMPLEMENTADA, MAS NÃO VALIDADA em alguns itens |
| S2 | fronteiras MQTT, credencial por dispositivo, auditoria e isolamento têm implementação/testes | `docs/evidence/s2/`, `docs/SEGURANCA.md` | CONCLUÍDA E VERIFICADA no escopo de software |
| S3 | command center, estados e componentes existem; captura/E2E não substituem validação em uso real | `docs/evidence/s3/` | IMPLEMENTADA, MAS NÃO VALIDADA em parte |
| S4 | Decision, WorkOrder, exportação e feedback estão representados e testados por unidade | `docs/evidence/s4/` | CONCLUÍDA COM PENDÊNCIAS |
| S5 | detectores, harness, guardrails e model card existem; dados são sintéticos ou externos não executados | `docs/AVALIACAO_ANOMALIA.md`, `docs/HONESTIDADE_METODOLOGICA_ML.md` | PARCIALMENTE IMPLEMENTADA |
| S6 | protocolo offline, armazenamento e reconstrução têm evidência; rodada oficial de resiliência não tem resultado publicado | `docs/evidence/s6/`, `docs/SYNC_PROTOCOL_V1.md` | PARCIALMENTE IMPLEMENTADA |
| S7 | Connectivity/Data Mule e topologia de gateway têm software e demo controlada; rádio/satélite são simulados ou stub | `docs/evidence/s7/`, `docs/CONECTIVIDADE.md` | SIMULADA / PARCIAL |
| S8 | firmware e testes host-side existem; placa, sensores, ESP-NOW, CAN real e bancada física não foram comprovados | `docs/evidence/s8/`, `docs/REPOSICIONAMENTO_ESCOPO_HARDWARE.md` | BLOQUEADA POR HARDWARE em tarefas físicas |
| S9 | Operation Graph, consequência e contexto de decisão têm código e testes; dados/impactos reais continuam externos | `docs/evidence/s9/` | CONCLUÍDA COM PENDÊNCIAS |
| S10 | métricas, health, retenção, backup, carga e deploy têm implementação; alguns resultados são de bancada | `docs/evidence/s10/`, `docs/DEPLOY.md` | CONCLUÍDA COM PENDÊNCIAS |
| S11 | capability matrix, proveniência, J1939, passport e adaptadores estão presentes | `docs/evidence/s11/` | CONCLUÍDA NO ESCOPO DE SOFTWARE |
| S12 | documentação, roteiro, pitch e pressure test existem; há uma síntese exploratória não empírica, mas não há entrevista real comprovada, amostra ampliada, piloto ou campo | `docs/evidence/s12/`, `docs/RESULTADOS_VALIDACAO_COMERCIAL.md` | PARCIALMENTE IMPLEMENTADA |
| S13 | edge, PWA, HLC, replicação, conflitos, apagão, backup e HTTPS têm implementação/evidência de bancada; gateway físico e soak real continuam pendentes | `docs/evidence/s13/` | IMPLEMENTADA EM SOFTWARE/BANCADA |
| S15 fechamento da bancada CAN | CAN validado com dados simulados fornecidos; MQTT ESP32, toolchain alvo e sensores continuam não validados | `docs/evidence/s15/S15_CAN_BENCH.md`, `docs/evidence/s14/MQTT_EXTERNAL_COMPATIBILITY.md` | PARCIALMENTE FECHADA |

## Tarefas que não devem ser chamadas de concluídas

- `S5-T5`: dataset público foi definido, mas a execução local dos arquivos e tabela de resultados não está comprovada.
- `S6-T5`: a rodada oficial de resiliência não tem números publicáveis neste checkout.
- `S7-T5`, `S7-T6`, `S7-T7`: rádio, satélite e gateway embarcado permanecem plano, stub ou simulação.
- `S8-T1` a `S8-T14`: o código de firmware e os testes host-side não comprovam placa, sensor, rádio, CAN ou máquina reais; a evidência S15 posterior comprova apenas CAN de bancada com dados simulados.
- `S12-T5`, `S12-T6`, `S12-T11`, `S12-T12`: existe uma síntese exploratória não empírica no working tree, mas não há entrevista real comprovada; ainda faltam 8-10 conversas, carta de piloto e acesso a máquina.
- `S13-T9`, `S13-T10`: gateway móvel e tempo confiável no hardware ainda dependem de instalação e ensaio.
- Toda tarefa S14 de enlace físico, cobertura, soak, autonomia ou LoRa: fora do escopo executado nesta auditoria e dependente de equipamento identificado.

## MQTT real: estado e fronteira

O repositório já possui `api_tcc/management/commands/mqtt_listen.py`, ACL, anti-spoof de tópico, identidade de dispositivo, deduplicação e o script `scripts/simular_mqtt.py`. O Compose também mantém broker e worker locais.

Isso prova que o caminho de software pode ser exercitado com um publisher provisionado. Não prova que o publisher ESP/Arduino externo da proprietária está conectado, que o broker dele é acessível ou que uma mensagem real foi persistida nesta execução.

Na atualização de 27/11, o adapter `api_tcc/services/mqtt_can_adapter.py` passou a mapear o formato CAN aninhado recebido. Ele rejeita a amostra atual porque faltam `message_id`/`id` e `vibracao`; também não foi criado um atalho para aceitar o topic raiz inseguro.

O teste operacional preparado está em [INTEGRACAO_MQTT_REAL.md](INTEGRACAO_MQTT_REAL.md).

## Correções/automações realizadas nesta auditoria

Foi corrigida a matriz de isolamento em `api_tcc/tests/test_tenant_isolation.py`, que não registrava as três rotas adicionadas por S13: `replication-push`, `replication-pull` e `local-time`. O alvo que falhou por esse motivo deixou de ser bloqueador. O erro de ambiente foi resolvido instalando o conjunto já declarado em `requirements-dev.txt`. O arquivo local preexistente `docs/COBERTURA_E_ENLACES.md` não foi sobrescrito.

## Bloqueios reais

- `P0`: nenhum bloqueador de software confirmado após a correção da matriz de rotas.
- `P1`: integração MQTT real sem broker/publisher/dados do ambiente externo; impede afirmar ingestão real.
- `P1`: build frontend depende de cadeia de certificados/uso de fontes externas; precisa de ambiente reprodutível ou fontes locais.
- `P1`: hardware LoRa, gateway e cenário de campo não identificados; bloqueiam S14 físico.
- `P1`: validação comercial e acesso a máquina não registrados; bloqueiam claims de problema/mercado/piloto.
- `P1`: MQTT da ESP32 bloqueado no ambiente local porque o broker está publicado somente em loopback; o endereço `192.168.1.100` informado no relato não foi confirmado como IPv4 atual.

## Retomada do roadmap após S15

S15 fica documentalmente fechado no recorte CAN de bancada e software. As tarefas S15-T1/T2 continuam dependentes de motor real ou rig físico. A próxima tarefa executável sem hardware adicional é S15-T3, especificação única de features e vetores de teste; ela deve começar sem transformar os 81 frames simulados em dados reais ou rótulos de falha.
- Avisos do pytest incluem incompatibilidade de versão ao desserializar modelos scikit-learn antigos; os testes passaram, mas os artefatos de modelo devem ser retreinados ou versionados antes de depender deles em produção.

## Próxima ação única

Executar a integração MQTT real conforme [INTEGRACAO_MQTT_REAL.md](INTEGRACAO_MQTT_REAL.md), começando pelo fornecimento seguro do endpoint do broker, topic e payload real. Esse passo valida a fronteira de maior valor com o menor número de dependências novas.

## Documentos deste fechamento

- [PENDENCIAS_PAOLA.md](PENDENCIAS_PAOLA.md)
- [MATRIZ_STATUS_ROADMAP.md](MATRIZ_STATUS_ROADMAP.md)
- [MAPA_DEPENDENCIAS_ROADMAP.md](MAPA_DEPENDENCIAS_ROADMAP.md)
- [RELATORIO_CORRECOES_AUDITORIA.md](RELATORIO_CORRECOES_AUDITORIA.md)
- [INTEGRACAO_MQTT_REAL.md](INTEGRACAO_MQTT_REAL.md)
