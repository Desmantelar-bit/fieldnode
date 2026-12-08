#include "audio_features.h"

#include <cmath>

namespace fieldnode::audio_features {

FeatureVector extract(const float* samples, const size_t count) {
  if (samples == nullptr || count < 2) return {NAN, NAN, NAN, false};
  double mean = 0.0;
  for (size_t i = 0; i < count; ++i) {
    if (!std::isfinite(samples[i])) return {NAN, NAN, NAN, false};
    mean += samples[i];
  }
  mean /= static_cast<double>(count);
  double energy = 0.0;
  double envelope = 0.0;
  double peak = 0.0;
  for (size_t i = 0; i < count; ++i) {
    const double centered = static_cast<double>(samples[i]) - mean;
    energy += centered * centered;
    envelope += std::fabs(centered);
    peak = fmax(peak, std::fabs(centered));
  }
  return {static_cast<float>(std::sqrt(energy / count)), static_cast<float>(peak), static_cast<float>(envelope / count), true};
}

}
