#pragma once

// Gerado de contracts/connectivity.v1.json; não editar.
namespace fieldnode::connectivity_policy {
constexpr const char* SCHEMA_VERSION = "connectivity.v1";
constexpr const char* POLICY_VERSION = "1";
constexpr const char* A_ORDER[] = {"http", "mqtt", "lora", "relay", "ble", "sat", "sat_sim"};
constexpr unsigned A_ORDER_COUNT = 7;
constexpr float A_MAX_COST_DAY = 5.000000F;
constexpr const char* B_ORDER[] = {"http", "mqtt", "relay", "mule"};
constexpr unsigned B_ORDER_COUNT = 4;
constexpr float B_MAX_COST_DAY = 0.000000F;
constexpr const char* C_ORDER[] = {"http", "mule", "relay"};
constexpr unsigned C_ORDER_COUNT = 3;
constexpr float C_MAX_COST_DAY = 0.000000F;
}
