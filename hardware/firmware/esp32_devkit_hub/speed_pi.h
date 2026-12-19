// speed_pi.h - discrete PI wheel-speed controller + encoder edge-period speed estimate for the GP36 hub.
// NEW FILE 2026-11-26 (MATLAB control lane P7). 2026-11-27: included via hub_logic.h (owner approval); NOT flashed, NOT tested on hardware.
// Same equations as matlab/control_v1/pi_step.m (checked against MATLAB test vectors: matlab/control_v1/host_test/).
// Gains from matlab/control_v1/results/p4_pi_design.json are for the ASSUMED small-car model; re-tune after system ID.
//
// PI (conditional-integration anti-windup, output saturation):
//   e = r - y ; Ic = I + Ki*Ts*e ; u = Kp*e + Ic
//   if u > umax: u = umax, and if e > 0 keep the old I     (do not wind up)
//   if u < umin: u = umin, and if e < 0 keep the old I
//   I = Ic (unless kept)
// u is a duty in [umin, umax]; the hub maps it to PWM (0..MAX_PWM). Braking is not done by the PI: on STOP the caller
// resets the PI and applies the brake mode. NOTE: the current firmware STOP (IN1 = IN2 = LOW, PWM 0) is a COAST on the
// L298N; a fast motor stop needs EN high with IN1 = IN2 (L298 datasheet "fast motor stop"). Changing that needs approval.
#pragma once
#include <stdint.h>

typedef struct {
  float kp, ki, ts;      // gains and sample time (s)
  float umin, umax;      // output limits (duty)
  float integ;           // integrator state
} SpeedPi;

static inline void speed_pi_init(SpeedPi* c, float kp, float ki, float ts, float umin, float umax) {
  c->kp = kp; c->ki = ki; c->ts = ts; c->umin = umin; c->umax = umax; c->integ = 0.0f;
}

static inline void speed_pi_reset(SpeedPi* c) { c->integ = 0.0f; }

// One controller step: r = speed reference (m/s), y = measured speed (m/s). Returns the duty.
static inline float speed_pi_step(SpeedPi* c, float r, float y) {
  const float e = r - y;
  float ic = c->integ + c->ki * c->ts * e;
  float u = c->kp * e + ic;
  if (u > c->umax) {
    u = c->umax;
    if (e > 0.0f) ic = c->integ;
  } else if (u < c->umin) {
    u = c->umin;
    if (e < 0.0f) ic = c->integ;
  }
  c->integ = ic;
  return u;
}

// Encoder speed from the time between the last two edges (LM393 output, one edge per slot).
// Call edge_speed_on_edge(now_us) from the GPIO interrupt (keep it short); call edge_speed_get(now_us) at Ts.
// A count-per-Ts estimate is too coarse at 20 slots/rev (65 mm wheel: 10.2 mm per edge -> 0.51 m/s per count at 20 ms).
typedef struct {
  volatile uint32_t last_us, prev_us;
  volatile uint8_t n;    // edges seen, saturates at 2
  float m_per_edge;      // 2*pi*r_wheel / slots
  uint32_t timeout_us;   // no edge for this long -> speed 0 (default 200 ms)
} EdgeSpeed;

static inline void edge_speed_init(EdgeSpeed* s, float m_per_edge, uint32_t timeout_us) {
  s->last_us = 0; s->prev_us = 0; s->n = 0; s->m_per_edge = m_per_edge; s->timeout_us = timeout_us;
}

static inline void edge_speed_on_edge(EdgeSpeed* s, uint32_t now_us) {
  s->prev_us = s->last_us; s->last_us = now_us;
  if (s->n < 2) s->n = (uint8_t)(s->n + 1);   // (no ++ on volatile: deprecated in C++20)
}

static inline float edge_speed_get(const EdgeSpeed* s, uint32_t now_us) {
  if (s->n < 2) return 0.0f;
  const uint32_t since = now_us - s->last_us;          // unsigned arithmetic survives micros() wrap-around
  const uint32_t dt = s->last_us - s->prev_us;
  if (since > s->timeout_us || dt == 0) return 0.0f;
  return s->m_per_edge / (1e-6f * (float)dt);
}
