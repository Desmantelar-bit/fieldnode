#pragma once

#include <stddef.h>

namespace fieldnode::features_contract {

constexpr size_t kMaxWindow = 128;
constexpr size_t kBandCount = 3;

struct FeatureVector {
  float mean;
  float stddev;
  float minimum;
  float maximum;
  float derivative_abs_mean;
  float rms;
  float peak;
  float crest;
  float kurtosis_pearson;
  float energy_bands[kBandCount];
  bool valid;
  bool finite_shape;
};

FeatureVector extract(const float* samples, size_t count, float sampling_rate_hz);

}
