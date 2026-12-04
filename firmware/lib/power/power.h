#pragma once

#include <stdint.h>

namespace fieldnode::power {

enum class State : uint8_t {
  BOOT, IDLE, ACTIVE, SENSOR_SAMPLING, CAN_RECEIVE, WIFI_CONNECTING,
  WIFI_CONNECTED, MQTT_TRANSMITTING, RADIO_TRANSMITTING, STORAGE_WRITE,
  DEEP_SLEEP, RECOVERY, ERROR
};

enum class Origin : uint8_t { MEASURED, DATASHEET, CONFIGURED, SIMULATED, ESTIMATED, UNKNOWN };
enum class Quality : uint8_t { VALID, MISSING, INVALID, SENSOR_DISCONNECTED, OUT_OF_RANGE };

struct Sample {
  State state;
  uint32_t duration_ms;
  float voltage_v;
  float current_a;
  Origin origin;
  Quality quality;
  uint32_t uptime_ms;
};

class Acquisition {
 public:
  virtual ~Acquisition() = default;
  virtual bool begin() = 0;
  virtual Sample read(State state, uint32_t uptime_ms) = 0;
};

float power_w(const Sample& sample);
bool valid(const Sample& sample);

}  // namespace fieldnode::power
