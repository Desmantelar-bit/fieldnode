# Pendências da Paola

Painel operacional. Contém somente itens que exigem informação, decisão, acesso, hardware, validação física ou contato externo. Bugs de software solucionáveis pelo agente não entram aqui.

## P1 · fechar integração do publisher externo via MQTT

**ID:** HUM-MQTT-01  
**Origem:** S2-T1, S8-T1, S13 e requisito concreto de integração  
**Status:** CAN DE BANCADA VALIDADO; MQTT ESP32 BLOQUEADO POR REDE E PROVISIONAMENTO

**Etapas e estado:**

1. **Compilação:** `NÃO VERIFICADA`; a configuração reproduzível está em `firmware/platformio.receiver.ini`, mas a tentativa PlatformIO foi bloqueada por `HTTPClientError` durante o download de `espressif32@6.6.0`.
2. **Provisionamento:** `NÃO EXECUTADO`; IDs reais e credencial individual ainda não foram configurados.
3. **Gravação:** `NÃO EXECUTADA`; nenhuma placa foi gravada.
4. **Conexão:** `BLOQUEADA`; o Mosquitto local está preso a `127.0.0.1:1884`, sem alcance pela interface Wi-Fi observada `10.91.195.46`.
5. **Publicação:** `PREPARADA EM CÓDIGO`; topics escopados, identidade, `message_id`, schema e buffer foram implementados na cópia de trabalho.
6. **Ingestão:** `BLOQUEADA PELO CONTRATO`; o backend rejeita payload sem `vibracao`, e não há sensor físico disponível.
7. **Persistência:** `NÃO EXECUTADA` com esse publisher.
8. **Dedupe:** `IMPLEMENTADA E TESTADA NO BACKEND`; falta confirmar o reenvio real do publisher.

**Próximo ensaio:** revisar e compilar a cópia preparada de `fieldnode_receptora_mqtt.cpp`, ajustar `FIELDNODE_DEVICE_ID` e `FIELDNODE_MACHINE_ID` aos ativos reais, provisionar a credencial individual fora do Git e executar somente a sequência possível. Só incluir `vibracao` quando existir uma fonte real para essa medição; não enviar zero fabricado.

**Não enviar:** senha em Git, `.env` commitado ou segredo colado neste documento. Se autenticação existir, fornecer por mecanismo seguro e temporário.

**Por quê:** a cópia recebida em `Downloads` usa topic raiz, conexão sem credenciais e payload sem campos obrigatórios. A cópia de trabalho na raiz foi preparada, mas a original não foi sobrescrita. O adapter já está preparado em `api_tcc/services/mqtt_can_adapter.py`, mas não pode fabricar vibração.

**Resultado esperado:** compilar em ambiente ESP32 funcional, gravar a placa e executar o roteiro em `docs/INTEGRACAO_MQTT_REAL.md`, registrando topic escopado, identidade, mensagem aceita somente se o contrato estiver completo, registro persistido e teste de duplicata. A evidência técnica preliminar está em `docs/evidence/s14/MQTT_EXTERNAL_COMPATIBILITY.md`.

**Esforço:** 15-30 min para reunir dados; 30-60 min de ensaio assistido.

## P1 · inventário e limites de hardware para S14

**ID:** HUM-HW-01  
**Origem:** S7-T5, S8-T4..T14, S13-T9..T10, S14-T2..T12  
**Status:** INVENTÁRIO CONFIRMADO; GATEWAY FÍSICO NÃO VALIDADO

**Inventário confirmado:**

- 2 ESP32: uma emissora e uma receptora;
- MCP2515 previsto nas duas placas;
- emissora gerando CAN simulado para bancada;
- receptora prevista como gateway;
- alimentação por USB/notebook;
- ausência de sensores físicos, inclusive sensor de vibração;
- ausência de LoRa;
- falha conhecida na inicialização do MCP2515 da receptora.

**Limite atual:** não há prova de gateway físico funcional, transmissão radiada, leitura de máquina real ou disponibilidade de sensor. O inventário não deve voltar para a lista como tarefa genérica de coleta.

**Resultado esperado:** usar esse inventário para decidir quais ensaios de bancada são executáveis e manter LoRa, sensores e validação em máquina como itens não disponíveis ou adiados.

**Esforço:** 30 min de inventário; o ensaio é separado.

## P1 · executar validação física segura em bancada

**ID:** HUM-FIS-01  
**Origem:** S8, S13 e S14  
**Status:** CAN VALIDADO EM BANCADA COM DADOS SIMULADOS; MQTT/GATEWAY AINDA NÃO VALIDADO

**Etapas que podem usar as duas ESP32 e os MCP2515, sem máquina real:**

1. inicialização da emissora e geração CAN simulada;
2. inicialização da receptora e leitura dos frames CAN simulados;
3. agregação dos PGNs e publicação MQTT da receptora;
4. reconexão Wi-Fi/MQTT, duplicata por `message_id` e recuperação após perda controlada de conectividade.

**Evidência incorporada:** bancada informada em 27/11/2026 com 81 pacotes, 0 PGNs desconhecidos, último PGN 61443 e decodificação CAN simulada. A evidência não foi associada a hash ou versão exata do firmware. O gateway MQTT continua não validado.

**Bloqueio restante:** a cópia de trabalho agora registra o código de retorno, quadros inválidos e timeout de recepção. O ambiente local do broker está exposto apenas em loopback; conexão da ESP32 ainda depende de rede acessível e provisionamento.

**O que fazer fisicamente:** com responsável presente, registrar placa, firmware, alimentação USB/notebook, log serial, frame CAN simulado, topic, ACK, reinício, perda de conectividade e recuperação. Não executar nem declarar teste de máquina real, LoRa, sensor de vibração, alcance ou autonomia.

**Onde registrar:** novos artefatos em `docs/evidence/` seguindo os checklists existentes. Não chamar resultado de campo se foi host ou bancada.

**Roteiro S15:** `docs/evidence/s15/S15_CAN_BENCH.md`.

**Resultado esperado:** evidência reproduzível de uma variável por vez, sem extrapolar alcance ou autonomia.

## P1 · obter entrevistas reais e acesso a máquina

**ID:** HUM-EXT-01  
**Origem:** S12-T5, S12-T6, S12-T11, S12-T12  
**Status:** SÍNTESE EXPLORATÓRIA DISPONÍVEL; ENTREVISTAS REAIS PENDENTES

**O que fazer:** não tratar `docs/RESULTADOS_VALIDACAO_COMERCIAL.md` como entrevista, participante ou fonte primária. Se os critérios do roadmap exigirem evidência empírica, recrutar 8-10 participantes reais, incluindo pelo menos 3 de manutenção e 2 operadores, usando `docs/ROTEIRO_VALIDACAO_COMERCIAL.md`. Registrar consentimento, perfil sem dados pessoais desnecessários, perguntas, respostas resumidas, recusas e viés de seleção somente quando a conversa ocorrer de fato.

**Resultado esperado:** manter a síntese separada da amostra empírica e só contabilizar entrevistas reais com evidência rastreável. Não solicitar confirmação retroativa nem criar participantes.

**Esforço:** 20-30 min por conversa, além de recrutamento.

## P2 · aprovar escopo de segurança do dispositivo

**ID:** HUM-SEC-01  
**Origem:** S8-T8  
**Status:** DECISÃO FUTURA; NÃO BLOQUEIA O CHECKOUT ATUAL

**O que fazer:** decidir se haverá placa dedicada para Flash Encryption/Secure Boot. Antes de qualquer eFuse, aprovar explicitamente chave, backup, recuperação, substituição e teste de firmware inválido. Não executar isso na placa de demonstração sem plano de recuperação.

**Resultado esperado:** quando houver placa dedicada e plano de recuperação, registrar a decisão sobre Flash Encryption/Secure Boot. Por enquanto o claim permitido continua sendo “credencial individual no backend, proteção contra extração física não validada”.

## P3 · evidências opcionais futuras

**ID:** HUM-FUT-01  
**Origem:** roadmap S14+ e S15+  
**Status:** ADIADA

Satélite real, soak de 14 dias, dataset rotulado amplo, autonomia de energia e piloto comercial não devem ser apresentados como entregas do checkout atual. Só abrir após hardware, autorização e método definidos.

## P1 · executar S14-T9 e S14-T10 físicos

**ID:** HUM-S14-T9-T10-01
**Status:** SOFTWARE PREPARADO; EXECUÇÃO FÍSICA PENDENTE

O repositório agora contém o contrato de energia, a interface de aquisição, o
relatório reproduzível e o plano de falhas em `docs/ENERGIA.md`,
`scripts/energy.py`, `scripts/soak_report.py` e `scripts/soak_faults.py`.

Ainda exigem hardware, local ou decisão humana: instrumento de corrente/tensão,
bateria ou fonte caracterizada, validação de picos, ensaio de 24 horas,
deep sleep/wake-up, gateway identificado, responsável e duas campanhas
independentes de 14 dias. Nenhum resultado deve ser preenchido como zero ou
estimado como medido. A campanha só começa quando o checklist de prontidão for
atendido; falha que invalide a continuidade cria novo `soak_id`.

## S15-T1 · fundação de campanha de dados

**Status:** SOFTWARE IMPLEMENTADO; COLETA FÍSICA PENDENTE

O contrato versionado está em `data/campaign/manifest.json`, com validação de
origem, intervalos, rótulos, revisores, hashes SHA-256 e relatório de qualidade
em `ml/campaign.py`. O manifesto permanece com zero sessões próprias de motor
real confirmadas. A meta de cinco sessões, 20 horas e duas revisões
independentes só pode ser encerrada com evidência externa verificável.

## S15-T2 · harness de falhas controladas

**Status:** HARNESS DE SOFTWARE IMPLEMENTADO; RIG FÍSICO PENDENTE

`ml/rig.py` cobre quatro cenários sintéticos, seeds reproduzíveis, baseline,
marcadores, hash de configuração e comparação numérica. Todos os resultados são
`SIMULATED`; não há declaração de validação física. Motor, sensores, proteção,
avaliação de risco e supervisão profissional continuam fora do checkout atual.

## S15-T3 · paridade de features

**Status:** IMPLEMENTAÇÃO PYTHON/C++ E VETORES CRIADOS; TESTE NATIVO PENDENTE DE COMPILAÇÃO

O contrato está em `ml/features/spec_v1.json`, com vetores compartilhados e
testes Python. O C++ foi preparado no diretório de features e ligado ao teste
nativo. A execução PlatformIO continua dependente do ambiente e das bibliotecas
disponíveis; nenhuma paridade física ou embarcada foi declarada.

## S15-T4 · resíduo térmico contextual

**Status:** PIPELINE EXPERIMENTAL IMPLEMENTADO; DADOS REAIS E CALIBRAÇÃO PENDENTES

O modelo por componente usa somente observações normais, suporta split por sessão,
intervalo superior e estado `FORA_DA_DISTRIBUICAO`. Os testes são sintéticos.
Não há resultado real de falso alarme, tempo até detecção ou desempenho por
componente neste checkout.

## P1 - validar S14-T11 e S14-T12 fora do software

**ID:** HUM-S14-T11-T12-01
**Status:** SOFTWARE IMPLEMENTADO; GPS/RSSI/PER FISICOS, RADIO E FIRMWARE PENDENTES

O checkout agora possui `LinkSample`, `GET/POST /api/v1/links/`, painel de
enlaces, mapa sem interpolacao e quadro Python com HKDF, AES-128-CTR, HMAC
truncado em 8 bytes e rejeicao de replay. Ainda nao existe hardware LoRa/BLE,
GPS ou sensor de RSSI/PER confirmado, e `DeviceCredential` nao possui material
secreto recuperavel para chave de radio.

Ficam pendentes: provisionamento seguro da chave, persistencia monotônica no
dispositivo, rate limit por device integrado ao receptor, firmware independente,
compilacao PlatformIO, vetores cruzados Python/firmware e ensaio de bancada.
Testes Python, `manage.py check`, migration check, lint, type-check e build do
frontend foram executados; isso nao equivale a bancada nem campo.
