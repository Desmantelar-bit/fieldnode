#include "ble_gatt.h"

#include <BLE2902.h>
#include <BLEDevice.h>

namespace fieldnode::ble_gatt {

class Server::Callbacks final : public BLECharacteristicCallbacks, public BLEServerCallbacks {
 public:
  explicit Callbacks(Server& owner) : owner_(owner) {}

  void onWrite(BLECharacteristic* characteristic) override {
    if (owner_.handler_ == nullptr) return;
    const std::string value = characteristic->getValue();
    if (!value.empty()) owner_.handler_(reinterpret_cast<const uint8_t*>(value.data()), value.size());
  }
  void onConnect(BLEServer*) override { owner_.connected_ = true; }
  void onDisconnect(BLEServer*) override { owner_.connected_ = false; BLEDevice::startAdvertising(); }

 private:
  Server& owner_;
};

bool Server::begin(const char* device_name, FrameHandler handler) {
  if (device_name == nullptr || handler == nullptr) return false;
  handler_ = handler;
  BLEDevice::init(device_name);
  server_ = BLEDevice::createServer();
  auto* callbacks = new Callbacks(*this);
  server_->setCallbacks(callbacks);
  BLEService* service = server_->createService(SERVICE_UUID);
  tx_ = service->createCharacteristic(TX_UUID, BLECharacteristic::PROPERTY_NOTIFY);
  tx_->addDescriptor(new BLE2902());
  rx_ = service->createCharacteristic(RX_UUID, BLECharacteristic::PROPERTY_WRITE);
  rx_->setCallbacks(callbacks);
  service->start();
  BLEAdvertising* advertising = BLEDevice::getAdvertising();
  advertising->addServiceUUID(SERVICE_UUID);
  advertising->setScanResponse(true);
  BLEDevice::startAdvertising();
  return true;
}

bool Server::notify(const uint8_t* data, const size_t length) {
  if (!connected_ || tx_ == nullptr || data == nullptr || length == 0) return false;
  tx_->setValue(data, length);
  tx_->notify();
  return true;
}

void Server::poll() {}

}  // namespace fieldnode::ble_gatt
