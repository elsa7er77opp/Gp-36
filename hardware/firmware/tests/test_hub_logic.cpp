// Unit tests for hub_logic.h (PC build): g++ -std=c++17 -I../esp32_devkit_hub test_hub_logic.cpp -o t && ./t
#include "hub_logic.h"
#include <cstdio>
#include <vector>
static int fails = 0, checks = 0;
#define CHECK(c) do { checks++; if (!(c)) { fails++; std::printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)

static HubLimits L = {300, 300, 50, 200};
static HubInputs ok_drive(uint32_t now) {
  HubInputs in{};
  in.now_ms = now; in.have_cmd = true; in.last_cmd_ms = now - 50; in.cmd_drive = true;
  in.cmd_left = 150; in.cmd_right = 150; in.have_luna = true; in.last_luna_ms = now - 10;
  in.luna_cm = 300; in.us_left_cm = 250; in.us_right_cm = -1;
  return in;
}
static std::vector<uint8_t> luna_frame(uint16_t d, uint16_t amp) {
  std::vector<uint8_t> f = {0x59, 0x59, (uint8_t)(d & 0xFF), (uint8_t)(d >> 8), (uint8_t)(amp & 0xFF), (uint8_t)(amp >> 8), 0x10, 0x09};
  uint8_t s = 0; for (auto b : f) s += b; f.push_back(s); return f;
}

int main() {
  // --- fail-safe decision ---
  MotorOut m = hub_decide(ok_drive(10000), L);
  CHECK(!m.stopped() && m.left == 150 && m.right == 150);

  HubInputs in = ok_drive(10000); in.have_cmd = false;
  CHECK(hub_decide(in, L).reasons & REASON_BOOT);

  in = ok_drive(10000); in.last_cmd_ms = 10000 - 301;              // link lost just after 300 ms
  m = hub_decide(in, L); CHECK(m.stopped() && (m.reasons & REASON_LINK_LOST) && m.left == 0 && m.right == 0);
  in.last_cmd_ms = 10000 - 300; CHECK(!hub_decide(in, L).stopped()); // exactly at limit still allowed

  in = ok_drive(10000); in.cmd_drive = false;
  CHECK(hub_decide(in, L).reasons & REASON_CMD_STOP);

  in = ok_drive(10000); in.last_luna_ms = 10000 - 400;
  CHECK(hub_decide(in, L).reasons & REASON_LUNA_STALE);
  in = ok_drive(10000); in.have_luna = false;
  CHECK(hub_decide(in, L).reasons & REASON_LUNA_STALE);
  in = ok_drive(10000); in.luna_cm = -1;
  CHECK(hub_decide(in, L).reasons & REASON_LUNA_STALE);

  in = ok_drive(10000); in.luna_cm = 49;
  CHECK(hub_decide(in, L).reasons & REASON_LOCAL_RANGE);
  in = ok_drive(10000); in.us_right_cm = 30;
  CHECK(hub_decide(in, L).reasons & REASON_LOCAL_RANGE);
  in = ok_drive(10000); in.luna_cm = 49; in.cmd_left = -100; in.cmd_right = -100;   // reversing away is allowed
  CHECK(!hub_decide(in, L).stopped());

  in = ok_drive(10000); in.cmd_left = 255; in.cmd_right = -255;                       // PWM cap
  m = hub_decide(in, L); CHECK(m.left == 200 && m.right == -200);

  in = ok_drive(5); in.last_cmd_ms = 4294967290u; in.last_luna_ms = 0;               // millis() wrap-around
  CHECK(!hub_decide(in, L).stopped());

  // --- TF-Luna parser ---
  LunaParser p; int done = 0;
  for (auto b : luna_frame(123, 500)) done += p.feed(b);
  CHECK(done == 1 && p.dist_cm == 123 && p.amp == 500);
  auto bad = luna_frame(80, 500); bad[8] ^= 0xFF; done = 0;
  for (auto b : bad) done += p.feed(b);
  CHECK(done == 0 && p.bad_frames == 1);
  done = 0; for (auto b : luna_frame(200, 50)) done += p.feed(b);                    // weak signal -> invalid
  CHECK(done == 1 && p.dist_cm == -1);
  LunaParser q; std::vector<uint8_t> noisy = {0x00, 0x59, 0x12, 0x59};             // garbage before a frame
  for (auto b : luna_frame(77, 1000)) noisy.push_back(b);
  done = 0; for (auto b : noisy) done += q.feed(b);
  CHECK(done == 1 && q.dist_cm == 77);

  // --- command parser ---
  Command c;
  CHECK(hub_parse_command("C,12,345678,DRIVE,120,-80", c) && c.type == 'C' && c.seq == 12 && c.drive && c.left == 120 && c.right == -80);
  CHECK(hub_parse_command("C,13,345700,STOP,0,0\n", c) && !c.drive);
  CHECK(hub_parse_command("P,7,1732100000123456", c) && c.type == 'P' && c.laptop_t == 1732100000123456ULL);
  CHECK(!hub_parse_command("C,13,1,DRIVE,300,0", c));      // out of range
  CHECK(!hub_parse_command("C,13,1,GO,1,1", c));
  CHECK(!hub_parse_command("C,13,1,DRIVE,10", c));
  CHECK(!hub_parse_command("X,1,2", c));
  CHECK(!hub_parse_command("C,abc,1,STOP,0,0", c));
  CHECK(!hub_parse_command("", c));

  // --- ultrasonic conversion ---
  CHECK(hub_us_to_cm(0) == -1);
  CHECK(hub_us_to_cm(5831) == 99 || hub_us_to_cm(5831) == 100);   // ~1 m

  // ===== 2026-11-27: short brake on every stop reason + closed-loop speed (PROMPT_FIRMWARE_BRAKE_PI.md) =====
  // brake mode per stop reason (after init)
  m = hub_decide(ok_drive(10000), L); CHECK(m.mode == MOTOR_RUN && !m.speed_mode);
  in = ok_drive(10000); in.cmd_drive = false;                 m = hub_decide(in, L);
  CHECK(m.mode == MOTOR_BRAKE && (m.reasons & REASON_CMD_STOP) && m.left == 0 && m.right == 0);
  in = ok_drive(10000); in.last_cmd_ms = 10000 - 301;         m = hub_decide(in, L);
  CHECK(m.mode == MOTOR_BRAKE && (m.reasons & REASON_LINK_LOST));
  in = ok_drive(10000); in.luna_cm = 30;                      m = hub_decide(in, L);
  CHECK(m.mode == MOTOR_BRAKE && (m.reasons & REASON_LOCAL_RANGE));
  in = ok_drive(10000); in.have_luna = false;                 m = hub_decide(in, L);
  CHECK(m.mode == MOTOR_BRAKE && (m.reasons & REASON_LUNA_STALE));
  in = ok_drive(10000); in.have_cmd = false;                  m = hub_decide(in, L);
  CHECK(m.mode == MOTOR_BRAKE && (m.reasons & REASON_BOOT));  // no command yet but init done -> brake
  // boot: before init the bridge is OFF (EN low), never brake and never drive, whatever the inputs say
  in = ok_drive(10000); in.init_pending = true;               m = hub_decide(in, L);
  CHECK(m.mode == MOTOR_OFF && (m.reasons & REASON_BOOT) && m.left == 0 && m.right == 0);
  { MotorOut d{0, 0, REASON_BOOT}; CHECK(d.mode == MOTOR_OFF); }   // default-constructed output is OFF
  // LINK_LOST timing unchanged: 300 ms still allowed, 301 ms brake
  in = ok_drive(10000); in.last_cmd_ms = 10000 - 300; CHECK(hub_decide(in, L).mode == MOTOR_RUN);

  // SPEED command parsing (backward compatible)
  CHECK(hub_parse_command("C,20,1000,SPEED,0.450,-0.250", c) && c.drive && c.speed && c.v_left > 0.449f && c.v_left < 0.451f && c.v_right < -0.249f && c.v_right > -0.251f);
  CHECK(hub_parse_command("C,21,1000,SPEED,0,0\n", c) && c.speed && c.v_left == 0.0f);
  CHECK(!hub_parse_command("C,22,1000,SPEED,1.5,0", c));      // above HUB_SPEED_CMD_MAX_MPS
  CHECK(!hub_parse_command("C,22,1000,SPEED,nan,0", c));
  CHECK(!hub_parse_command("C,22,1000,SPEED,0.3", c));
  CHECK(!hub_parse_command("C,22,1000,SPEED,0.3,x", c));
  CHECK(hub_parse_command("C,23,1000,DRIVE,120,-80", c) && !c.speed && c.left == 120);   // old format still works

  // closed-loop speed: PI drives, stop reason -> brake + integrator reset (stop has priority)
  HubSpeedCtl sc; hub_speed_init(sc, 0.06976f, 6.976f, 0.02f, 200.0f / 255.0f);
  in = ok_drive(10000); in.cmd_speed = true; in.tgt_left_mps = 0.45f; in.tgt_right_mps = 0.45f;
  float meas[2] = {0.0f, 0.0f};
  for (int k = 0; k < 10; k++) { m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true); }
  CHECK(m.mode == MOTOR_RUN && m.speed_mode && m.left > 0 && m.left <= 200 && sc.pi[0].integ > 0.0f);
  int16_t held = m.left;
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, false);    // between PI ticks the PWM is held
  CHECK(m.left == held);
  in.last_cmd_ms = 10000 - 301;                                       // link lost while the PI is active
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true);
  CHECK(m.mode == MOTOR_BRAKE && m.left == 0 && m.right == 0 && sc.pi[0].integ == 0.0f && sc.pi[1].integ == 0.0f && sc.pwm[0] == 0);
  in = ok_drive(10000); in.cmd_speed = true; in.tgt_left_mps = 0.45f; in.tgt_right_mps = 0.45f;
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true);     // restart begins from a zero integrator
  CHECK(m.left > 0 && sc.pi[0].integ > 0.0f && sc.pi[0].integ < 0.07f);
  in.cmd_drive = false;                                               // CMD_STOP
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true);
  CHECK(m.mode == MOTOR_BRAKE && m.left == 0 && sc.pi[0].integ == 0.0f);
  in = ok_drive(10000); in.cmd_speed = true; in.tgt_left_mps = 0.45f; in.tgt_right_mps = 0.45f; in.us_left_cm = 20;  // LOCAL_RANGE
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true);
  CHECK(m.mode == MOTOR_BRAKE && (m.reasons & REASON_LOCAL_RANGE) && m.left == 0);
  in.tgt_left_mps = -0.3f; in.tgt_right_mps = -0.3f;                 // reversing away from the obstacle is allowed
  for (int k = 0; k < 5; k++) { m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true); }
  CHECK(m.mode == MOTOR_RUN && m.left < 0 && m.left >= -200);
  in.tgt_left_mps = 0.3f; in.us_left_cm = 250;                        // sign change -> that side's integrator reset
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true);
  CHECK(m.left > 0 && sc.pi[0].integ < 0.05f && m.right < 0);
  in.tgt_left_mps = 0.0f;                                             // zero target -> coast on that side, reset
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true);
  CHECK(m.mode == MOTOR_RUN && m.left == 0 && sc.pi[0].integ == 0.0f);
  in.tgt_left_mps = 1.0f; in.tgt_right_mps = 1.0f;                    // saturation at MAX_PWM, no wind-up
  for (int k = 0; k < 200; k++) { m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true); }
  CHECK(m.left == 200 && m.right == 200 && sc.pi[0].integ < 1.0f);
  in = ok_drive(10000);                                               // open-loop DRIVE: PI not used, reset
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true);
  CHECK(m.mode == MOTOR_RUN && m.left == 150 && sc.pi[0].integ == 0.0f);
  in = ok_drive(10000); in.init_pending = true; in.cmd_speed = true; in.tgt_left_mps = 0.45f;   // boot: OFF, no PI
  m = hub_decide(in, L); hub_speed_tick(sc, m, meas, 200, true);
  CHECK(m.mode == MOTOR_OFF && m.left == 0 && sc.pi[0].integ == 0.0f);

  std::printf("%d checks, %d failures\n", checks, fails);
  return fails ? 1 : 0;
}
