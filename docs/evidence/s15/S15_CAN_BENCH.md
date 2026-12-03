# S15 - Primeira bancada ESP32 + MCP2515

**Estado:** CAN validado em bancada com dados simulados; MQTT da ESP32 não validado.

**Data da bancada informada:** 27/11/2026. As fotos e o log foram fornecidos nesta rodada, mas não estão presentes no workspace para hash ou associação comprovável a uma versão exata do firmware. A evidência é registrada como artefato fornecido, não como build reproduzível.

## Configuração comparada

| Item | Emissora | Receptora | Estado |
|---|---|---|---|
| Controlador | MCP2515 | MCP2515 | declarado nos dois códigos |
| CS | GPIO 5 | GPIO 5 | compatível em código; fiação não verificada |
| SCK/MISO/MOSI | GPIO 18/19/23 | GPIO 18/19/23 | compatível em código; fiação não verificada |
| CAN | 250 kbps | 250 kbps | compatível em código |
| Clock MCP2515 | 8 MHz | 8 MHz | compatível em código; cristal físico não verificado |
| Fonte | USB/notebook | USB/notebook | inventário informado; tensão física não medida |
| Origem dos valores | PGNs gerados | leitura dos frames | simulado, não ECU agrícola |

## Diagnóstico da falha de inicialização

Não existe evidência de que a causa seja uma divergência entre os dois firmwares. As hipóteses ficam classificadas assim:

- **Confirmada:** a receptora não teve inicialização física do MCP2515 comprovada; o código apenas contém o caminho de erro.
- **Provável:** alimentação, CS, ligação SPI, transceiver, cristal de 8 MHz ou módulo MCP2515 da receptora.
- **Provável:** ausência de terminação ou ligação CAN entre os módulos pode impedir transmissão, mas não explica sozinha uma falha em `CAN.begin`.
- **Não verificada:** compatibilidade exata da biblioteca `mcp_can` com a placa, versão do core ESP32 e modelo físico do módulo.
- **Não verificada:** seleção de clock real do módulo. O código declara `MCP_8MHZ`, mas isso não mede o cristal instalado.

## Evidência CAN incorporada

O log serial fornecido registra:

- 81 pacotes recebidos;
- 0 PGNs desconhecidos;
- último PGN recebido: 61443;
- decodificação de motor, torque, temperaturas, combustível, hidráulico, lubrificação, transmissão, horímetro e odômetro;
- mensagens de espera para PGNs sem amostra observada;
- painel serial pausado com indicação de que a recepção CAN continuava.

**Classificação:** CAN validado em bancada com dados simulados, conforme evidência serial fornecida.

**Limites:** os quadros vieram da ESP32 emissora com valores gerados pelo firmware. Isso não comprova ECU agrícola, sensores físicos, calibração, máquina real, gateway MQTT ou operação de campo.

## Correções de software

A receptora agora registra:

- código retornado por `CAN.begin`;
- contagem de quadros inválidos;
- rejeição explícita de payload CAN que não tenha 8 bytes;
- timestamp de recebimento do último quadro válido;
- aviso periódico de timeout sem quadro válido.

Isso melhora a evidência da bancada, mas não transforma um erro elétrico em sucesso. O firmware continua parando após falha de inicialização, evitando publicar telemetria sem controlador CAN funcional.

O projeto também passou a declarar a dependência `MCP_CAN_lib` 1.5.1 e ganhou a configuração específica `firmware/platformio.receiver.ini`. A reprodução pretendida é:

```text
cd firmware
pio run -c platformio.receiver.ini -e esp32_receiver
```

Nesta execução, o PlatformIO não chegou ao compilador: tentou instalar `espressif32@6.6.0` e ficou bloqueado durante o download. Portanto, a configuração foi preparada, mas a compilação ESP32 continua não verificada.

## Decisão sobre vibração

O contrato atual mantém `vibracao` como obrigatório porque `LeituraTelemetria.vibracao` não aceita nulo e o cálculo de severidade, trust score, detecção de anomalia, normalização e serialização usam um número. O receptor declara `vibracao_disponivel=false` e não fabrica zero; por isso seu payload não é uma leitura aceita pelo contrato atual.

Não foi feita uma alteração parcial para aceitar `indisponivel`, `nao_instalado` ou `leitura_invalida`. Uma mudança correta exigiria migração não destrutiva para nulabilidade ou estado explícito, atualização dos cálculos e de todos os consumidores, além de testes de ausência. Até essa decisão de produto e modelo, a rejeição é intencional e auditável.

## Roteiro físico reproduzível

Preencher somente durante a bancada, sem inferir valores:

| Campo | Registro |
|---|---|
| Data e responsável | |
| Placa emissora e revisão | |
| Placa receptora e revisão | |
| Módulo MCP2515 emissor e receptor | |
| Clock marcado no módulo | |
| Alimentação medida em cada módulo | |
| CS, SCK, MISO e MOSI conferidos | |
| CANH/CANL e terminação conferidos | |
| Resultado de `CAN.begin` emissora | |
| Resultado de `CAN.begin` receptora | |
| Frames enviados e erros da emissora | |
| Frames recebidos e timeout da receptora | |
| Logs seriais anexados | |
| Fotos ou evidência elétrica autorizada | |
| Falha observada e ação tomada | |

### Critério de conclusão

Só marcar a bancada como validada quando houver log serial das duas placas, resultado de inicialização, transmissão, recepção e identificação dos valores como simulados. Compilação host-side ou análise estática não conta como validação física.
