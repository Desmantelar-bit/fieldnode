#include <SPI.h>
#include <mcp_can.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// =====================================================
// CONFIGURACOES DE REDE E MQTT
// =====================================================
const char* WIFI_SSID     = "SEU_WIFI";
const char* WIFI_PASSWORD = "SUA_SENHA";

const char* MQTT_BROKER   = "broker.hivemq.com"; // Ensaio controlado; não é broker de produção
const int   MQTT_PORT     = 1883;
const char* FIELDNODE_DEVICE_ID = "esp32-gateway-bench-01";
const char* FIELDNODE_MACHINE_ID = "CAN-BENCH-01";
// Preencha por provisionamento seguro. Nunca versione credenciais reais.
const char* MQTT_USERNAME = "";
const char* MQTT_PASSWORD = "";
const char* MQTT_CLIENT   = FIELDNODE_DEVICE_ID;

char TOPICO_TELEMETRIA[96];
char TOPICO_STATUS[96];
char TOPICO_COMANDO[96];

WiFiClient espClient;
PubSubClient mqtt(espClient);

unsigned long tTentativaMQTT = 0;
unsigned long sequenceTelemetry = 0;

// =====================================================
// CONFIGURACOES CAN (MCP2515)
// =====================================================
#define CS_PIN 5
#define CAN_SPEED CAN_250KBPS
#define CLOCK MCP_8MHZ

MCP_CAN CAN(CS_PIN);

// =====================================================
// CONTROLE DO PAINEL E TELEMETRIA
// =====================================================
unsigned long tPainel = 0;
bool painelPausado = false;
bool atualizarAgora = false;

unsigned long pacotesRecebidos = 0;
unsigned long quadrosInvalidos = 0;
unsigned long pgnsDesconhecidos = 0;
unsigned long ultimoPGN = 0;
unsigned long ultimoFrameCAN = 0;
unsigned long ultimoAvisoCAN = 0;
const unsigned long CAN_TIMEOUT_MS = 3000;

// =====================================================
// DADOS DOS SENSORES
// =====================================================
struct DadosFieldNode {
  float rpm, torque;
  bool motorRecebido;

  float carga, acelerador;
  bool cargaRecebida;

  float consumo;
  bool consumoRecebido;

  float tempLiquido, tempGases, tempOleo;
  bool temperaturasRecebidas;

  float temperaturaAr;
  byte pressaoArBruta;
  bool arRecebido;

  float tempHidraulica, nivelHidraulico;
  bool hidraulicoRecebido;

  float pressaoBomba, nivelOleo;
  float pressaoOleo, nivelAuxiliar;
  bool pressoesRecebidas;

  float bateria;
  bool bateriaRecebida;

  float pressaoTransmissao, tempTransmissao;
  bool transmissaoRecebida;

  float nivelCombustivel;
  bool combustivelRecebido;

  double horas;
  bool horimetroRecebido;

  double distancia;
  bool odometroRecebido;

  double combustivelTotal;
  bool combustivelTotalRecebido;

  float torqueInformado, rpmDesejada;
  bool desempenhoRecebido;

  byte identificador65528;
  float valor65528;
  bool proprietario65528Recebido;

  byte identificador65534;
  byte estado1, estado2;
  float valor65534;
  bool proprietario65534Recebido;

  byte identificador65535;
  byte estado65535;
  bool proprietario65535Recebido;
};

DadosFieldNode dados = {};

// =====================================================
// LEITURA DOS BYTES E PGN J1939
// =====================================================
uint16_t ler16(byte *d, int pos) {
  return (uint16_t)d[pos] | ((uint16_t)d[pos + 1] << 8);
}

uint32_t ler32(byte *d, int pos) {
  return (uint32_t)d[pos] |
         ((uint32_t)d[pos + 1] << 8) |
         ((uint32_t)d[pos + 2] << 16) |
         ((uint32_t)d[pos + 3] << 24);
}

unsigned long calculaPGN(unsigned long id) {
  id = id & 0x1FFFFFFF;
  byte pf = (id >> 16) & 0xFF;
  byte ps = (id >> 8) & 0xFF;
  if (pf >= 240) {
    return ((unsigned long)pf << 8) | ps;
  }
  return ((unsigned long)pf << 8);
}

// =====================================================
// PROCESSAMENTO DOS DADOS CAN
// =====================================================
void processaDados(unsigned long pgn, byte *d) {
  ultimoPGN = pgn;

  switch (pgn) {
    case 61444:
      dados.rpm = ler16(d, 3) * 0.125;
      dados.torque = d[2] - 125;
      dados.motorRecebido = true;
      break;

    case 61443:
      dados.carga = d[2];
      dados.acelerador = d[1] * 0.4;
      dados.cargaRecebida = true;
      break;

    case 65266:
      dados.consumo = ler16(d, 0) * 0.05;
      dados.consumoRecebido = true;
      break;

    case 65262:
      dados.tempLiquido = d[0] - 40;
      dados.tempGases = d[1] - 40;
      dados.tempOleo = ler16(d, 2) * 0.03125 - 273;
      dados.temperaturasRecebidas = true;
      break;

    case 65270:
      dados.temperaturaAr = d[2] - 40;
      dados.pressaoArBruta = d[1];
      dados.arRecebido = true;
      break;

    case 65128:
      dados.tempHidraulica = d[0] - 40;
      dados.nivelHidraulico = d[2] * 0.4;
      dados.hidraulicoRecebido = true;
      break;

    case 65263:
      dados.pressaoBomba = d[0] * 0.58;
      dados.nivelOleo = d[2] * 0.4;
      dados.pressaoOleo = d[3] * 0.58;
      dados.nivelAuxiliar = d[7] * 0.4;
      dados.pressoesRecebidas = true;
      break;

    case 65271:
      dados.bateria = ler16(d, 6) * 0.05;
      dados.bateriaRecebida = true;
      break;

    case 65272:
      dados.pressaoTransmissao = d[3] * 2.32;
      dados.tempTransmissao = ler16(d, 4) * 0.03125 - 273;
      dados.transmissaoRecebida = true;
      break;

    case 65276:
      dados.nivelCombustivel = d[1] * 0.4;
      dados.combustivelRecebido = true;
      break;

    case 65253:
      dados.horas = ler32(d, 0) * 0.05;
      dados.horimetroRecebido = true;
      break;

    case 65217:
      dados.distancia = ler32(d, 0) * 0.005;
      dados.odometroRecebido = true;
      break;

    case 65257:
      dados.combustivelTotal = ler32(d, 4) * 0.5;
      dados.combustivelTotalRecebido = true;
      break;

    case 65247:
      dados.torqueInformado = d[0] - 125;
      dados.rpmDesejada = ler16(d, 1) * 0.125;
      dados.desempenhoRecebido = true;
      break;

    case 65528:
      dados.identificador65528 = d[0];
      dados.valor65528 = ler16(d, 1) * 0.725;
      dados.proprietario65528Recebido = true;
      break;

    case 65534:
      dados.identificador65534 = d[0];
      dados.estado1 = d[1];
      dados.estado2 = d[2];
      dados.valor65534 = ler32(d, 4) * 0.05;
      dados.proprietario65534Recebido = true;
      break;

    case 65535:
      dados.identificador65535 = d[0];
      dados.estado65535 = d[1];
      dados.proprietario65535Recebido = true;
      break;

    default:
      pgnsDesconhecidos++;
      break;
  }
}

// =====================================================
// CALLBACK E CONEXAO MQTT
// =====================================================
void callbackMQTT(char* topic, byte* payload, unsigned int length) {
  if (strcmp(topic, TOPICO_COMANDO) != 0) return;
  if (length == 0) return;
  char cmd = (char)payload[0];

  if (cmd == 'p' || cmd == 'P') {
    painelPausado = true;
    Serial.println("\n[MQTT] Painel Serial PAUSADO remotamente.");
  } else if (cmd == 'r' || cmd == 'R') {
    painelPausado = false;
    atualizarAgora = true;
    Serial.println("\n[MQTT] Painel Serial RETOMADO remotamente.");
  }
}

void gerenciaConexaoMQTT() {
  if (WiFi.status() != WL_CONNECTED) return;

  if (!mqtt.connected()) {
    unsigned long agora = millis();
    // Tenta reconectar a cada 5 segundos sem travar a leitura CAN
    if (agora - tTentativaMQTT >= 5000) {
      tTentativaMQTT = agora;
      Serial.print("[MQTT] Conectando ao broker... ");

      // Last Will: avisa se o FieldNode ficar offline. A credencial é opcional
      // apenas para ensaio local explicitamente configurado.
      bool conectado = false;
      if (MQTT_USERNAME[0] != '\0') {
        conectado = mqtt.connect(
          MQTT_CLIENT, MQTT_USERNAME, MQTT_PASSWORD,
          TOPICO_STATUS, 0, true, "offline"
        );
      } else {
        conectado = mqtt.connect(MQTT_CLIENT, TOPICO_STATUS, 0, true, "offline");
      }
      if (conectado) {
        Serial.println("CONECTADO!");
        mqtt.publish(TOPICO_STATUS, "online", true);
        mqtt.subscribe(TOPICO_COMANDO);
      } else {
        Serial.print("Falhou, rc=");
        Serial.println(mqtt.state());
      }
    }
  } else {
    mqtt.loop();
  }
}

// =====================================================
// PUBLICACAO DOS DADOS EM JSON VIA MQTT
// =====================================================
void publicaTelemetriaMQTT() {
  if (!mqtt.connected()) return;

  JsonDocument doc;

  unsigned long messageSequence = sequenceTelemetry++;
  char messageId[96];
  snprintf(messageId, sizeof(messageId), "%s-%lu", FIELDNODE_DEVICE_ID, messageSequence);

  // Metadados exigidos pelo contrato FieldNode. A hora é de uptime porque a
  // placa não possui RTC/NTP validado neste protótipo.
  doc["device_id"] = FIELDNODE_DEVICE_ID;
  doc["maquina_id"] = FIELDNODE_MACHINE_ID;
  doc["message_id"] = messageId;
  doc["sequence_number"] = messageSequence;
  doc["schema_version"] = "1.2";
  doc["source"] = "mqtt";
  doc["transport"] = "mqtt";
  doc["time_source"] = "unsynced";
  doc["uptime_ms"] = millis();
  doc["data_origin"] = "simulado_can";
  doc["vibracao_disponivel"] = false;
  doc["pacotes_rx"] = pacotesRecebidos;
  doc["ultimo_pgn"] = ultimoPGN;

  if (dados.motorRecebido) {
    JsonObject motor = doc["motor"].to<JsonObject>();
    motor["rpm"] = dados.rpm;
    motor["torque_pct"] = dados.torque;
  }

  if (dados.cargaRecebida) {
    JsonObject carga = doc["carga_acel"].to<JsonObject>();
    carga["carga_pct"] = dados.carga;
    carga["acelerador_pct"] = dados.acelerador;
  }

  if (dados.consumoRecebido) {
    doc["consumo_lh"] = dados.consumo;
  }

  if (dados.temperaturasRecebidas) {
    JsonObject temp = doc["temperaturas"].to<JsonObject>();
    temp["liquido_c"] = dados.tempLiquido;
    temp["gases_c"] = dados.tempGases;
    temp["oleo_c"] = dados.tempOleo;
  }

  if (dados.arRecebido) {
    JsonObject ar = doc["admissao_ar"].to<JsonObject>();
    ar["temp_c"] = dados.temperaturaAr;
    ar["pressao_raw"] = dados.pressaoArBruta;
  }

  if (dados.hidraulicoRecebido) {
    JsonObject hid = doc["hidraulico"].to<JsonObject>();
    hid["temp_c"] = dados.tempHidraulica;
    hid["nivel_pct"] = dados.nivelHidraulico;
  }

  if (dados.pressoesRecebidas) {
    JsonObject lub = doc["lubrificacao"].to<JsonObject>();
    lub["pressao_bomba_psi"] = dados.pressaoBomba;
    lub["nivel_oleo_pct"] = dados.nivelOleo;
    lub["pressao_oleo_psi"] = dados.pressaoOleo;
    lub["nivel_aux_pct"] = dados.nivelAuxiliar;
  }

  if (dados.bateriaRecebida) {
    doc["bateria_v"] = dados.bateria;
  }

  if (dados.transmissaoRecebida) {
    JsonObject trans = doc["transmissao"].to<JsonObject>();
    trans["pressao_psi"] = dados.pressaoTransmissao;
    trans["temp_c"] = dados.tempTransmissao;
  }

  if (dados.combustivelRecebido) {
    doc["nivel_combustivel_pct"] = dados.nivelCombustivel;
  }

  if (dados.horimetroRecebido)   doc["horimetro_h"] = dados.horas;
  if (dados.odometroRecebido)    doc["odometro_km"] = dados.distancia;
  if (dados.combustivelTotalRecebido) doc["combustivel_total_l"] = dados.combustivelTotal;

  if (dados.proprietario65534Recebido) {
    JsonObject prop = doc["proprietario_65534"].to<JsonObject>();
    prop["id"] = dados.identificador65534;
    prop["estado1"] = dados.estado1;
    prop["estado2"] = dados.estado2;
    prop["valor"] = dados.valor65534;
  }

  char bufferJSON[1536];
  size_t necessario = measureJson(doc);
  if (necessario >= sizeof(bufferJSON)) {
    Serial.print("[MQTT] Payload excede buffer: ");
    Serial.println(necessario);
    return;
  }
  size_t tamanho = serializeJson(doc, bufferJSON);

  if (mqtt.publish(TOPICO_TELEMETRIA, bufferJSON, tamanho)) {
    Serial.println("[MQTT] Telemetria publicada com sucesso.");
  } else {
    Serial.println("[MQTT] Erro ao publicar (verifique tamanho do buffer).");
  }
}

// =====================================================
// FUNCOES DE EXIBICAO SERIAL (MANTIDAS)
// =====================================================
void separador() {
  Serial.println("--------------------------------------------------");
}

void mostrar(const char *nome, float valor, const char *unidade, bool alerta) {
  Serial.print(nome);
  Serial.print(": ");
  Serial.print(valor, 2);
  Serial.print(" ");
  Serial.print(unidade);
  Serial.println(alerta ? "  [ALERTA]" : "  [NORMAL]");
}

void mostrarInfo(const char *nome, double valor, const char *unidade) {
  Serial.print(nome);
  Serial.print(": ");
  Serial.print(valor, 2);
  Serial.print(" ");
  Serial.println(unidade);
}

void aguardando(const char *nome) {
  Serial.print(nome);
  Serial.println(": aguardando primeiro pacote");
}

void mostraPainel() {
  Serial.println("\n\n==================================================");
  Serial.println("              FIELDNODE - RECEPTORA");
  Serial.println("==================================================");
  Serial.print("Wi-Fi: ");
  Serial.print(WiFi.status() == WL_CONNECTED ? "OK" : "OFF");
  Serial.print(" | MQTT: ");
  Serial.println(mqtt.connected() ? "CONECTADO" : "DESCONECTADO");

  Serial.print("Pacotes recebidos: ");
  Serial.println(pacotesRecebidos);
  Serial.print("Quadros invalidos: ");
  Serial.println(quadrosInvalidos);
  Serial.print("PGNs desconhecidos: ");
  Serial.println(pgnsDesconhecidos);
  Serial.print("Ultimo PGN recebido: ");
  Serial.println(ultimoPGN);
  separador();

  Serial.println("\n>>> MOTOR");
  if (dados.motorRecebido) {
    mostrar("Rotacao do motor", dados.rpm, "RPM", dados.rpm > 2200 || dados.rpm < 500);
    mostrar("Torque do motor", dados.torque, "%", dados.torque > 100 || dados.torque < 0);
  } else aguardando("Motor");

  Serial.println("\n>>> CARGA E ACELERADOR");
  if (dados.cargaRecebida) {
    mostrar("Carga do motor", dados.carga, "%", dados.carga > 90);
    mostrar("Acelerador", dados.acelerador, "%", dados.acelerador > 95);
  } else aguardando("Carga e acelerador");

  Serial.println("\n>>> CONSUMO E COMBUSTIVEL");
  if (dados.consumoRecebido) mostrar("Consumo", dados.consumo, "L/h", dados.consumo > 80);
  if (dados.combustivelRecebido) mostrar("Nivel do tanque", dados.nivelCombustivel, "%", dados.nivelCombustivel < 15);
  if (dados.combustivelTotalRecebido) mostrarInfo("Combustivel total", dados.combustivelTotal, "L");

  Serial.println("\n>>> TEMPERATURAS DO MOTOR");
  if (dados.temperaturasRecebidas) {
    mostrar("Temperatura do liquido", dados.tempLiquido, "C", dados.tempLiquido > 105);
    mostrar("Temperatura dos gases", dados.tempGases, "C", dados.tempGases > 100);
    mostrar("Temperatura do oleo", dados.tempOleo, "C", dados.tempOleo > 120);
  } else aguardando("Temperaturas");

  Serial.println("\n>>> SISTEMA ELETRICO");
  if (dados.bateriaRecebida) {
    mostrar("Tensao da bateria", dados.bateria, "V", dados.bateria < 22 || dados.bateria > 28);
  } else aguardando("Bateria");

  Serial.println("\n>>> HORIMETRO E ODOMETRO");
  if (dados.horimetroRecebido) mostrarInfo("Horas de operacao", dados.horas, "h");
  if (dados.odometroRecebido) mostrarInfo("Distancia acumulada", dados.distancia, "km");

  separador();
  Serial.println("Comando P: pausar painel | R: retomar painel");
  Serial.println("==================================================");
}

void verificaComandos() {
  while (Serial.available() > 0) {
    char comando = Serial.read();
    if ((comando == 'p' || comando == 'P') && !painelPausado) {
      painelPausado = true;
      Serial.println("\nPAINEL PAUSADO! Digite R para retomar.");
    } else if ((comando == 'r' || comando == 'R') && painelPausado) {
      painelPausado = false;
      atualizarAgora = true;
      Serial.println("\nPAINEL RETOMADO!");
    }
  }
}

// =====================================================
// SETUP E LOOP
// =====================================================
void setup() {
  Serial.begin(115200);
  snprintf(TOPICO_TELEMETRIA, sizeof(TOPICO_TELEMETRIA),
           "fieldnode/%s/telemetria", FIELDNODE_DEVICE_ID);
  snprintf(TOPICO_STATUS, sizeof(TOPICO_STATUS),
           "fieldnode/%s/status", FIELDNODE_DEVICE_ID);
  snprintf(TOPICO_COMANDO, sizeof(TOPICO_COMANDO),
           "fieldnode/%s/comando", FIELDNODE_DEVICE_ID);
  SPI.begin(18, 19, 23, CS_PIN);

  byte resultadoCAN = CAN.begin(MCP_ANY, CAN_SPEED, CLOCK);
  if (resultadoCAN != CAN_OK) {
    Serial.print("ERRO: MCP2515 nao inicializou; codigo=");
    Serial.println(resultadoCAN);
    Serial.println("Verifique alimentacao, CS, SPI, transceiver e cristal.");
    while (1) delay(1000);
  }
  CAN.setMode(MCP_NORMAL);
  ultimoFrameCAN = millis();
  Serial.println("MCP2515 inicializado com sucesso!");

  // Inicializa Wi-Fi
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Conectando ao Wi-Fi");
  unsigned long tWifi = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - tWifi < 10000) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();

  // Configura MQTT e aumenta buffer interno para suportar o JSON completo
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  mqtt.setBufferSize(1536);
  mqtt.setCallback(callbackMQTT);
}

void loop() {
  verificaComandos();
  gerenciaConexaoMQTT();

  // Leitura continua do barramento CAN
  while (CAN.checkReceive() == CAN_MSGAVAIL) {
    unsigned long id = 0;
    byte tamanho = 0;
    byte dadosCAN[8] = {0};

    byte resultadoLeitura = CAN.readMsgBuf(&id, &tamanho, dadosCAN);
    if (resultadoLeitura != CAN_OK) {
      quadrosInvalidos++;
      Serial.print("[CAN] Falha ao ler quadro; codigo=");
      Serial.println(resultadoLeitura);
    } else if (tamanho != 8) {
      quadrosInvalidos++;
      Serial.print("[CAN] Quadro rejeitado por tamanho: ");
      Serial.println(tamanho);
    } else {
      unsigned long pgn = calculaPGN(id);
      pacotesRecebidos++;
      ultimoFrameCAN = millis();
      processaDados(pgn, dadosCAN);
    }
  }

  unsigned long agora = millis();
  if (agora - ultimoFrameCAN >= CAN_TIMEOUT_MS
      && agora - ultimoAvisoCAN >= CAN_TIMEOUT_MS) {
    ultimoAvisoCAN = agora;
    Serial.print("[CAN] Timeout: nenhum quadro valido ha ");
    Serial.print(agora - ultimoFrameCAN);
    Serial.println(" ms.");
  }

  if (agora - tPainel >= 1000 || atualizarAgora) {
    tPainel = agora;
    atualizarAgora = false;

    // 1. Publica sempre no MQTT (mesmo se o Serial estiver pausado)
    publicaTelemetriaMQTT();

    // 2. Atualiza o Serial se nao estiver pausado
    if (!painelPausado) {
      mostraPainel();
    }
  }
}
