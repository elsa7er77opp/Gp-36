// Compile-only check of speed_pi.h with the ESP32 (xtensa) toolchain from the Arduino install.
// No host C/C++ compiler is installed on this laptop, so this file is compiled, NOT executed (no flashing).
#include "../../../hardware/firmware/esp32_devkit_hub/speed_pi.h"
float run_vector(const float* r, const float* y, float* u, int n, float kp, float ki, float ts, float umax) {
  SpeedPi c; speed_pi_init(&c, kp, ki, ts, 0.0f, umax);
  float acc = 0.0f;
  for (int k = 0; k < n; ++k) { u[k] = speed_pi_step(&c, r[k], y[k]); acc += u[k]; }
  EdgeSpeed s; edge_speed_init(&s, 0.0102f, 200000u); edge_speed_on_edge(&s, 1000u); edge_speed_on_edge(&s, 35000u);
  return acc + edge_speed_get(&s, 40000u);
}
