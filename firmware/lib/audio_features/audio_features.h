#pragma once

#include <stddef.h>

namespace fieldnode::audio_features {

struct FeatureVector {
  float rms;
  float peak;
  float envelope_mean;
  bool valid;
};

// Calcula estatísticas em RAM e descarta as amostras após o retorno.
FeatureVector extract(const float* samples, size_t count);

}
