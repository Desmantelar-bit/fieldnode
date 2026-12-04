#pragma once

#include <Arduino.h>
#include <BLECharacteristic.h>
#include <BLEServer.h>
#include <BLEService.h>

namespace fieldnode::ble_gatt {

inline constexpr char SERVICE_UUID[] = "6e400001-b5a3-f393-e0a9-e50e24dcca9e";
inline constexpr char TX_UUID[] = "6e400003-b5a3-f393-e0a9-e50e24dcca9e";
inline constexpr char RX_UUID[] = "6e400002-b5a3-f393-e0a9-e50e24dcca9e";

using FrameHandler = void (*)(const uint8_t* data, size_t length);

class Server {
 public:
  bool begin(const char* device_name, FrameHandler handler);
  bool connected() const { return connected_; }
  bool notify(const uint8_t* data, size_t length);
  void poll();

 private:
  class Callbacks;
  BLEServer* server_ = nullptr;
  BLECharacteristic* tx_ = nullptr;
  BLECharacteristic* rx_ = nullptr;
  FrameHandler handler_ = nullptr;
  volatile bool connected_ = false;
};

}  // namespace fieldnode::ble_gatt
