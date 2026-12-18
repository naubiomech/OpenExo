#pragma once
#include "Arduino.h"

// Host stand-ins for the little-endian conversion helpers in Utilities.cpp.
namespace utils {
    inline void float_to_short_fixed_point_bytes(float value, uint8_t* bytes, uint8_t scale) {
        int16_t raw = static_cast<int16_t>(value * scale);
        std::memcpy(bytes, &raw, sizeof(raw));
    }
    inline void short_fixed_point_bytes_to_float(uint8_t* bytes, float* value, uint8_t scale) {
        int16_t raw;
        std::memcpy(&raw, bytes, sizeof(raw));
        *value = static_cast<float>(raw) / scale;
    }
}
