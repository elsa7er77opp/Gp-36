// hub_logic.h - pure logic of the hub (no Arduino calls), so it can be unit-tested on a PC.
// Tested by hardware/firmware/tests/test_hub_logic.cpp (g++ on the laptop or in CI).
#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
#include "speed_pi.h"   // 2026-11-27: closed-loop wheel speed (owner approval 2026-11-27, PROMPT_FIRMWARE_BRAKE_PI.md)

// ---------------- Motor decision (fail-safe) -----------------------------------
enum StopReason : uint8_t {
  REASON_NONE        = 0,
  REASON_CMD_STOP    = 1 << 0,  // laptop asked for STOP (or never sent DRIVE)
  REASON_LINK_LOST   = 1 << 1,  // no valid command within CMD_TIMEOUT_MS
  REASON_LUNA_STALE  = 1 << 2,  // TF-Luna data too old or never received
  REASON_LOCAL_RANGE = 1 << 3,  // something closer than LOCAL_STOP_CM in front
  REASON_BOOT        = 1 << 4,  // no command received since power-up
};

// Motor output stage (2026-11-27). ST L298 datasheet, "Bidirectional DC motor control" table:
//   Ven = H, C = D        -> fast motor stop (short brake through the bridge)
//   Ven = L, C = X, D = X -> free running motor stop (coast)
// Brake used here: EN high (BRAKE_PWM duty) with IN1 = IN2 = LOW, i.e. both LOW-side switches on.
// LOW-LOW is chosen so the safe boot state (EN low, IN low) and the brake differ only by EN.
enum MotorMode : uint8_t {
  MOTOR_OFF   = 0,  // EN low, IN1 = IN2 = LOW: bridge off (coast). Only before init is done.
  MOTOR_BRAKE = 1,  // EN high (BRAKE_PWM), IN1 = IN2 = LOW: short brake. Every stop reason after init.
  MOTOR_RUN   = 2,  // driving allowed: signed PWM (0 = coast, as before)
};

struct HubInputs {
  uint32_t now_ms;
  bool     have_cmd;          // at least one valid command since boot
  uint32_t last_cmd_ms;       // receive time of the last valid command
  bool     cmd_drive;         // last command mode was DRIVE
  int16_t  cmd_left;          // -255..255
  int16_t  cmd_right;
  bool     have_luna;
  uint32_t last_luna_ms;
  int16_t  luna_cm;           // -1 = invalid
  int16_t  us_left_cm;        // -1 = no echo
  int16_t  us_right_cm;
  // 2026-11-27 additions (zero = old behaviour, so older callers and tests keep their meaning):
  bool     init_pending;      // true until setup() has finished -> MOTOR_OFF (EN low), never brake or drive
  bool     cmd_speed;         // last command was SPEED (closed-loop target speeds below); cmd_drive is also true
  float    tgt_left_mps;      // SPEED targets, m/s, signed
  float    tgt_right_mps;
};

struct HubLimits {
  uint32_t cmd_timeout_ms;
  uint32_t luna_timeout_ms;
  int16_t  local_stop_cm;
  int16_t  max_pwm;
};

struct MotorOut {
  int16_t left;    // signed PWM after limits; 0 when stopped
  int16_t right;
  uint8_t reasons; // StopReason bits; 0 = driving allowed
  uint8_t mode = MOTOR_OFF;   // MotorMode; default = bridge off (safe)
  bool  speed_mode = false;   // MOTOR_RUN with closed-loop speed: left/right are set by hub_speed_tick()
  float tgt_left = 0.0f, tgt_right = 0.0f;   // m/s targets in speed mode
  bool stopped() const { return reasons != REASON_NONE; }
};

static inline int16_t hub_clamp(int16_t v, int16_t lim) {
  if (v > lim) return lim;
  if (v < -lim) return -lim;
  return v;
}

// Motors run only if EVERY condition is true; otherwise both outputs are 0 and the mode is BRAKE
// (OFF before init). Stop always wins: any reason bit -> no drive, whatever the command or the PI says.
static inline MotorOut hub_decide(const HubInputs& in, const HubLimits& lim) {
  MotorOut o{0, 0, REASON_NONE};
  if (!in.have_cmd) o.reasons |= REASON_BOOT;
  else {
    if (in.now_ms - in.last_cmd_ms > lim.cmd_timeout_ms) o.reasons |= REASON_LINK_LOST;
    if (!in.cmd_drive) o.reasons |= REASON_CMD_STOP;
  }
  if (!in.have_luna || in.now_ms - in.last_luna_ms > lim.luna_timeout_ms || in.luna_cm < 0)
    o.reasons |= REASON_LUNA_STALE;
  bool forward = in.cmd_speed ? (in.tgt_left_mps > 0.0f || in.tgt_right_mps > 0.0f)
                              : (in.cmd_left > 0 || in.cmd_right > 0);
  if (forward) {
    if (in.luna_cm >= 0 && in.luna_cm < lim.local_stop_cm) o.reasons |= REASON_LOCAL_RANGE;
    if (in.us_left_cm >= 0 && in.us_left_cm < lim.local_stop_cm) o.reasons |= REASON_LOCAL_RANGE;
    if (in.us_right_cm >= 0 && in.us_right_cm < lim.local_stop_cm) o.reasons |= REASON_LOCAL_RANGE;
  }
  if (in.init_pending) { o.reasons |= REASON_BOOT; o.mode = MOTOR_OFF; return o; }
  if (o.reasons != REASON_NONE) { o.mode = MOTOR_BRAKE; return o; }
  o.mode = MOTOR_RUN;
  if (in.cmd_speed) {
    o.speed_mode = true; o.tgt_left = in.tgt_left_mps; o.tgt_right = in.tgt_right_mps;   // PWM from hub_speed_tick()
  } else {
    o.left = hub_clamp(in.cmd_left, lim.max_pwm);
    o.right = hub_clamp(in.cmd_right, lim.max_pwm);
  }
  return o;
}

// ---------------- Closed-loop wheel speed (speed_pi.h) -------------------------------
// One PI per side on |speed| (the LM393 encoder gives no direction); the sign comes from the target.
// A target sign change or a zero target resets that side's integrator (zero target = coast, PWM 0).
// Call hub_speed_tick() on EVERY loop pass right after hub_decide(); pi_due = true once per Ts.
// If the decision is not MOTOR_RUN in speed mode (any stop reason, OFF, or open-loop DRIVE), both integrators
// are reset at once and the held PWM is cleared: the brake is never overridden and a restart begins from zero.
struct HubSpeedCtl {
  SpeedPi pi[2];
  int8_t  dir[2];
  int16_t pwm[2];        // last PI output, held between PI ticks
};

static inline void hub_speed_reset(HubSpeedCtl& s) {
  for (int i = 0; i < 2; i++) { speed_pi_reset(&s.pi[i]); s.dir[i] = 0; s.pwm[i] = 0; }
}

static inline void hub_speed_init(HubSpeedCtl& s, float kp, float ki, float ts, float umax) {
  for (int i = 0; i < 2; i++) speed_pi_init(&s.pi[i], kp, ki, ts, 0.0f, umax);
  hub_speed_reset(s);
}

static inline void hub_speed_tick(HubSpeedCtl& s, MotorOut& m, const float meas_mps[2], int16_t max_pwm, bool pi_due) {
  if (m.mode != MOTOR_RUN || !m.speed_mode) { hub_speed_reset(s); return; }   // stop has priority
  const float tgt[2] = {m.tgt_left, m.tgt_right};
  for (int i = 0; i < 2; i++) {
    const int8_t d = tgt[i] > 0.0f ? 1 : (tgt[i] < 0.0f ? -1 : 0);
    if (d != s.dir[i]) { speed_pi_reset(&s.pi[i]); s.dir[i] = d; s.pwm[i] = 0; }
    if (d == 0) { s.pwm[i] = 0; continue; }
    if (pi_due) {
      const float u = speed_pi_step(&s.pi[i], fabsf(tgt[i]), meas_mps[i]);
      int16_t p = (int16_t)(u * 255.0f + 0.5f);
      if (p > max_pwm) p = max_pwm;
      if (p < 0) p = 0;
      s.pwm[i] = (int16_t)(d * p);
    }
  }
  m.left = s.pwm[0]; m.right = s.pwm[1];
}

// ---------------- TF-Luna UART frame parser --------------------------------------
// 9-byte frame: 0x59 0x59 Dist_L Dist_H Amp_L Amp_H Temp_L Temp_H Checksum (low byte of sum of bytes 0..7).
struct LunaParser {
  uint8_t buf[9];
  uint8_t n = 0;
  int16_t dist_cm = -1;
  uint16_t amp = 0;
  uint32_t bad_frames = 0;
  // Feed one byte; returns true when a valid frame was completed.
  bool feed(uint8_t b) {
    if (n == 0 && b != 0x59) return false;
    if (n == 1 && b != 0x59) { n = 0; return false; }
    buf[n++] = b;
    if (n < 9) return false;
    n = 0;
    uint8_t sum = 0;
    for (int i = 0; i < 8; i++) sum += buf[i];
    if (sum != buf[8]) {
      // Bad checksum (or we locked onto a 0x59 data byte): re-sync on the next 0x59 0x59 inside the buffer.
      bad_frames++;
      for (uint8_t k = 1; k < 9; k++) {
        if (buf[k] == 0x59 && (k == 8 || buf[k + 1] == 0x59)) {
          for (uint8_t j = k; j < 9; j++) buf[n++] = buf[j];
          break;
        }
      }
      return false;
    }
    uint16_t d = (uint16_t)buf[2] | ((uint16_t)buf[3] << 8);
    amp = (uint16_t)buf[4] | ((uint16_t)buf[5] << 8);
    // TF-Luna datasheet: amplitude < 100 or 0xFFFF -> distance unreliable.
    dist_cm = (amp < 100 || amp == 0xFFFF) ? -1 : (int16_t)d;
    return true;
  }
};

// ---------------- Command parser ---------------------------------------------------
// Laptop -> ESP32 text packets (one per UDP datagram):
//   C,<seq>,<laptop_ms>,<STOP|DRIVE>,<left>,<right>   drive/stop heartbeat (send >= 10 Hz), left/right = PWM
//   C,<seq>,<laptop_ms>,SPEED,<left_mps>,<right_mps> closed-loop target wheel speeds in m/s (added 2026-11-27;
//                                                     backward compatible: STOP / DRIVE lines parse as before)
//   P,<seq>,<laptop_us>                               ping for clock offset (time sync)
struct Command {
  char type = 0;          // 'C' or 'P'
  uint32_t seq = 0;
  uint64_t laptop_t = 0;  // ms for C, us for P
  bool drive = false;      // DRIVE or SPEED (both are driving commands)
  int16_t left = 0, right = 0;
  bool speed = false;      // SPEED command
  float v_left = 0.0f, v_right = 0.0f;   // m/s
};

#ifndef HUB_SPEED_CMD_MAX_MPS
#define HUB_SPEED_CMD_MAX_MPS 1.0f      // PDS R10 upper speed; larger targets are rejected (packet ignored)
#endif

static inline bool hub_parse_mps(const char* p, char** e, float* v) {
  double d = strtod(p, e);
  if (*e == p) return false;
  if (!(d >= -HUB_SPEED_CMD_MAX_MPS && d <= HUB_SPEED_CMD_MAX_MPS)) return false;   // also rejects NaN
  *v = (float)d;
  return true;
}

static inline bool hub_parse_command(const char* s, Command& c) {
  if (!s || (s[0] != 'C' && s[0] != 'P') || s[1] != ',') return false;
  c = Command();
  c.type = s[0];
  char* p = (char*)s + 2;
  char* e;
  unsigned long seq = strtoul(p, &e, 10);
  if (e == p || *e != ',') return false;
  c.seq = (uint32_t)seq; p = e + 1;
  unsigned long long t = strtoull(p, &e, 10);
  if (e == p) return false;
  c.laptop_t = (uint64_t)t;
  if (c.type == 'P') return (*e == '\0' || *e == '\n');
  if (*e != ',') return false;
  p = e + 1;
  if (strncmp(p, "SPEED,", 6) == 0) {
    p += 6;
    float vl, vr;
    if (!hub_parse_mps(p, &e, &vl) || *e != ',') return false;
    p = e + 1;
    if (!hub_parse_mps(p, &e, &vr) || (*e != '\0' && *e != '\n')) return false;
    c.drive = true; c.speed = true; c.v_left = vl; c.v_right = vr;
    return true;
  }
  if (strncmp(p, "DRIVE,", 6) == 0) { c.drive = true; p += 6; }
  else if (strncmp(p, "STOP,", 5) == 0) { c.drive = false; p += 5; }
  else return false;
  long l = strtol(p, &e, 10);
  if (e == p || *e != ',') return false;
  p = e + 1;
  long r = strtol(p, &e, 10);
  if (e == p || (*e != '\0' && *e != '\n')) return false;
  if (l < -255 || l > 255 || r < -255 || r > 255) return false;
  c.left = (int16_t)l; c.right = (int16_t)r;
  return true;
}

// HC-SR04: echo pulse (us) -> cm; -1 if no echo. Speed of sound 343 m/s at ~20 C.
static inline int16_t hub_us_to_cm(uint32_t pulse_us) {
  if (pulse_us == 0) return -1;
  return (int16_t)((pulse_us * 343UL) / 20000UL);
}
