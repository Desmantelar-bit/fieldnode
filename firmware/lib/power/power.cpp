#include "power.h"

#include <cmath>

namespace fieldnode::power {

bool valid(const Sample& sample) {
  return sample.quality == Quality::VALID && std::isfinite(sample.voltage_v) &&
         std::isfinite(sample.current_a) && sample.voltage_v >= 0.0F && sample.current_a >= 0.0F;
}

float power_w(const Sample& sample) {
  return valid(sample) ? sample.voltage_v * sample.current_a : NAN;
}

}  // namespace fieldnode::power
