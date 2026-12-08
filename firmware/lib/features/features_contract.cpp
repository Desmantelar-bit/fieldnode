#include "features_contract.h"

#include <cmath>

namespace fieldnode::features_contract {
namespace {
constexpr double kPi = 3.14159265358979323846;
constexpr double kEpsilon = 1e-12;

FeatureVector invalid() {
  FeatureVector result{};
  result.valid = false;
  result.finite_shape = false;
  return result;
}
}

FeatureVector extract(const float* samples, const size_t count, const float sampling_rate_hz) {
  if (samples == nullptr || count < 2 || count > kMaxWindow || !std::isfinite(sampling_rate_hz) || sampling_rate_hz <= 0.0F) return invalid();
  FeatureVector result{};
  double mean = 0.0;
  for (size_t i = 0; i < count; ++i) {
    if (!std::isfinite(samples[i])) return invalid();
    mean += samples[i];
  }
  mean /= static_cast<double>(count);
  result.mean = static_cast<float>(mean);
  result.minimum = samples[0];
  result.maximum = samples[0];
  double variance = 0.0;
  double fourth = 0.0;
  double derivative = 0.0;
  double peak = 0.0;
  for (size_t i = 0; i < count; ++i) {
    const double raw = samples[i];
    const double centered = raw - mean;
    const double square = centered * centered;
    variance += square;
    fourth += square * square;
    peak = fmax(peak, fabs(centered));
    result.minimum = fmin(result.minimum, samples[i]);
    result.maximum = fmax(result.maximum, samples[i]);
    if (i > 0) derivative += fabs((static_cast<double>(samples[i]) - samples[i - 1]) * sampling_rate_hz);
  }
  variance /= static_cast<double>(count);
  result.stddev = static_cast<float>(sqrt(variance));
  result.rms = result.stddev;
  result.peak = static_cast<float>(peak);
  result.derivative_abs_mean = static_cast<float>(derivative / static_cast<double>(count - 1));
  result.finite_shape = variance > kEpsilon;
  if (result.finite_shape) {
    result.crest = static_cast<float>(peak / sqrt(variance));
    result.kurtosis_pearson = static_cast<float>((fourth / static_cast<double>(count)) / (variance * variance));
  }
  for (size_t bin = 0; bin <= count / 2; ++bin) {
    double real = 0.0;
    double imag = 0.0;
    for (size_t n = 0; n < count; ++n) {
      const double hann = 0.5 - 0.5 * cos(2.0 * kPi * static_cast<double>(n) / static_cast<double>(count - 1));
      const double angle = -2.0 * kPi * static_cast<double>(bin * n) / static_cast<double>(count);
      const double value = (static_cast<double>(samples[n]) - mean) * hann;
      real += value * cos(angle);
      imag += value * sin(angle);
    }
    const double frequency = static_cast<double>(bin) * sampling_rate_hz / static_cast<double>(count);
    const double power = real * real + imag * imag;
    if (frequency >= 0.0 && frequency < 1.0) result.energy_bands[0] += static_cast<float>(power);
    else if (frequency >= 1.0 && frequency < 2.0) result.energy_bands[1] += static_cast<float>(power);
    else if (frequency >= 2.0 && frequency < 4.0) result.energy_bands[2] += static_cast<float>(power);
  }
  result.valid = true;
  return result;
}
}
