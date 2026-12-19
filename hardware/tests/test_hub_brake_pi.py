"""Short brake on every stop reason + closed-loop speed (2026-11-27) - HOST / SIMULATION ONLY, NOT A HARDWARE PASS.

Owner approval 2026-11-27 (review/plan_W10/PROMPT_FIRMWARE_BRAKE_PI.md). There is no host C/C++ compiler on this
laptop, so the C++ unit test hardware/firmware/tests/test_hub_logic.cpp is COMPILED for the ESP32 (-Werror) but not
executed. This file runs the SAME test vectors on the Python copy of the logic in hardware/laptop/hub_sim.py
(decide_mode, SpeedCtl, pi_step) and checks that the C sources contain the statements that copy relies on.
It also runs HubLink.set_speed() against hub_sim over localhost UDP (simulation; times say nothing about hardware).

Run from the project root:  venv\\Scripts\\python -m unittest hardware.tests.test_hub_brake_pi -v
"""
import os
import sys
import time
import unittest

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(HERE, "..", "laptop"))
import hub_link  # noqa: E402
import hub_sim as H  # noqa: E402

FW = os.path.join(ROOT, "hardware", "firmware", "esp32_devkit_hub")
SIM_CMD_PORT, LINK_DATA_PORT = 15305, 15306      # different from the other hardware tests
LABEL = "simulation, not a physical pass"


def ok_drive(now=10000, **kw):
    a = dict(now_ms=now, have_cmd=True, last_cmd_ms=now - 50, drive=True, left=150, right=150, have_luna=True,
             last_luna_ms=now - 10, luna_cm=300, us_l=250, us_r=-1, init_pending=False, speed=False, tgt_l=0.0,
             tgt_r=0.0)
    a.update(kw)
    return a


def dm(a):
    return H.decide_mode(**a)


class TestBrakePerReason(unittest.TestCase):
    def test_run_when_all_ok(self):
        self.assertEqual(dm(ok_drive())["mode"], H.MOTOR_RUN)

    def test_every_stop_reason_brakes(self):
        cases = {"CMD_STOP": ok_drive(drive=False), "LINK_LOST": ok_drive(last_cmd_ms=10000 - 301),
                 "LOCAL_RANGE": ok_drive(luna_cm=30), "LUNA_STALE": ok_drive(have_luna=False),
                 "BOOT(no command yet)": ok_drive(have_cmd=False)}
        bits = {"CMD_STOP": H.R_CMD_STOP, "LINK_LOST": H.R_LINK_LOST, "LOCAL_RANGE": H.R_LOCAL_RANGE,
                "LUNA_STALE": H.R_LUNA_STALE, "BOOT(no command yet)": H.R_BOOT}
        for name, a in cases.items():
            m = dm(a)
            with self.subTest(reason=name):
                self.assertEqual(m["mode"], H.MOTOR_BRAKE)
                self.assertTrue(m["reasons"] & bits[name])
                self.assertEqual((m["left"], m["right"]), (0, 0))

    def test_before_init_is_off_not_brake(self):
        m = dm(ok_drive(init_pending=True))
        self.assertEqual(m["mode"], H.MOTOR_OFF)
        self.assertTrue(m["reasons"] & H.R_BOOT)

    def test_link_lost_timing_unchanged(self):
        self.assertEqual(dm(ok_drive(last_cmd_ms=10000 - 300))["mode"], H.MOTOR_RUN)
        self.assertEqual(dm(ok_drive(last_cmd_ms=10000 - 301))["mode"], H.MOTOR_BRAKE)


class TestSpeedPi(unittest.TestCase):
    def setUp(self):
        self.c = H.SpeedCtl()
        self.meas = [0.0, 0.0]

    def run_n(self, a, n, due=True):
        m = None
        for _ in range(n):
            m = self.c.tick(dm(a), self.meas, due)
        return m

    def spd(self, **kw):
        return ok_drive(speed=True, tgt_l=0.45, tgt_r=0.45, **kw)

    def test_pi_drives_then_link_loss_brakes_and_resets(self):
        m = self.run_n(self.spd(), 10)
        self.assertEqual(m["mode"], H.MOTOR_RUN)
        self.assertTrue(0 < m["left"] <= H.MAX_PWM and self.c.integ[0] > 0)
        held = m["left"]
        self.assertEqual(self.run_n(self.spd(), 1, due=False)["left"], held)      # held between PI ticks
        m = self.run_n(self.spd(last_cmd_ms=10000 - 301), 1)
        self.assertEqual(m["mode"], H.MOTOR_BRAKE)
        self.assertEqual((m["left"], m["right"]), (0, 0))
        self.assertEqual(self.c.integ, [0.0, 0.0])
        m = self.run_n(self.spd(), 1)                                             # restart from zero
        self.assertTrue(m["left"] > 0 and 0 < self.c.integ[0] < 0.07)

    def test_cmd_stop_and_local_range_brake(self):
        self.run_n(self.spd(), 5)
        m = self.run_n(self.spd(drive=False), 1)
        self.assertEqual((m["mode"], m["left"], self.c.integ[0]), (H.MOTOR_BRAKE, 0, 0.0))
        m = self.run_n(self.spd(us_l=20), 1)
        self.assertEqual(m["mode"], H.MOTOR_BRAKE)
        self.assertTrue(m["reasons"] & H.R_LOCAL_RANGE)

    def test_reverse_sign_change_zero_and_saturation(self):
        m = self.run_n(ok_drive(speed=True, tgt_l=-0.3, tgt_r=-0.3, us_l=20), 5)   # reversing away: allowed
        self.assertEqual(m["mode"], H.MOTOR_RUN)
        self.assertTrue(-H.MAX_PWM <= m["left"] < 0)
        m = self.run_n(ok_drive(speed=True, tgt_l=0.3, tgt_r=-0.3), 1)
        self.assertTrue(m["left"] > 0 and self.c.integ[0] < 0.05 and m["right"] < 0)
        m = self.run_n(ok_drive(speed=True, tgt_l=0.0, tgt_r=-0.3), 1)
        self.assertEqual((m["left"], self.c.integ[0]), (0, 0.0))
        m = self.run_n(ok_drive(speed=True, tgt_l=1.0, tgt_r=1.0), 200)
        self.assertEqual((m["left"], m["right"]), (H.MAX_PWM, H.MAX_PWM))
        self.assertLess(self.c.integ[0], 1.0)                                    # no wind-up past the limit

    def test_open_loop_drive_and_boot_reset_pi(self):
        self.run_n(self.spd(), 5)
        m = self.run_n(ok_drive(), 1)
        self.assertEqual((m["mode"], m["left"], self.c.integ[0]), (H.MOTOR_RUN, 150, 0.0))
        self.run_n(self.spd(), 5)
        m = self.run_n(self.spd(init_pending=True), 1)
        self.assertEqual((m["mode"], m["left"], self.c.integ[0]), (H.MOTOR_OFF, 0, 0.0))

    def test_pi_step_matches_design_gains(self):
        u, i = H.pi_step(0.0, 0.45, 0.0)
        self.assertAlmostEqual(i, 6.976 * 0.02 * 0.45, places=9)
        self.assertAlmostEqual(u, 0.06976 * 0.45 + i, places=9)


class TestCSourcesMatchPort(unittest.TestCase):
    """The Python copy is only evidence if the C code has the same statements."""

    def read(self, name):
        with open(os.path.join(FW, name), encoding="utf-8") as f:
            return f.read()

    def test_statements(self):
        h, ino, cfg = self.read("hub_logic.h"), self.read("esp32_devkit_hub.ino"), self.read("config.h")
        for s in ["if (in.init_pending) { o.reasons |= REASON_BOOT; o.mode = MOTOR_OFF; return o; }",
                  "if (o.reasons != REASON_NONE) { o.mode = MOTOR_BRAKE; return o; }",
                  "if (m.mode != MOTOR_RUN || !m.speed_mode) { hub_speed_reset(s); return; }",
                  "if (d != s.dir[i]) { speed_pi_reset(&s.pi[i]); s.dir[i] = d; s.pwm[i] = 0; }",
                  "int16_t p = (int16_t)(u * 255.0f + 0.5f);", "uint8_t mode = MOTOR_OFF;"]:
            self.assertIn(s, h)
        for s in ["if (mode == MOTOR_BRAKE) {", "digitalWrite(a, LOW); digitalWrite(b, LOW); pwmWrite(en, ch, (uint8_t)BRAKE_PWM); return;",
                  "digitalWrite(PIN_MOT_ENA, LOW); digitalWrite(PIN_MOT_ENB, LOW);", "in.init_pending = !motorsReady;",
                  "hub_speed_tick(speedCtl, motor, meas, MAX_PWM, piDue);", "motorsReady = true;"]:
            self.assertIn(s, ino)
        for s in ["#define CMD_TIMEOUT_MS     300", "#define PI_PERIOD_MS        20", "#define PI_KP          0.06976f",
                  "#define PI_KI           6.976f", "#define MAX_PWM            200"]:
            self.assertIn(s, cfg)
        # decide-call order in loop(): decide -> PI tick -> apply (stop priority inside one pass)
        i_dec, i_tick, i_app = ino.index("motor = hub_decide(in, LIMITS);"), ino.index("hub_speed_tick(speedCtl"), \
            ino.rindex("applyMotors(motor);")
        self.assertTrue(i_dec < i_tick < i_app)


class TestSpeedOverUdpSim(unittest.TestCase):
    def setUp(self):
        self.sim = H.HubSim(laptop_addr=("127.0.0.1", LINK_DATA_PORT), cmd_port=SIM_CMD_PORT).start()
        self.link = hub_link.HubLink("127.0.0.1", cmd_port=SIM_CMD_PORT, data_port=LINK_DATA_PORT,
                                     bind_ip="127.0.0.1", drive_lease_s=0.3).start()

    def tearDown(self):
        self.link.close()
        self.sim.close()

    def test_speed_tracks_then_stop_brakes(self):
        t0 = time.monotonic()
        while time.monotonic() - t0 < 1.5:
            self.link.set_speed(0.45, 0.45)
            time.sleep(0.05)
        v = self.sim.wheel_mps[0]
        print(f"\n  [{LABEL}] wheel speed after 1.5 s at target 0.45 m/s: {v:.3f} m/s, PWM {self.sim.motor[0]}", flush=True)
        self.assertEqual(self.sim.mode, H.MOTOR_RUN)
        self.assertLess(abs(v - 0.45), 0.03)
        self.link.set_stop()
        t1 = time.monotonic()
        while self.sim.mode != H.MOTOR_BRAKE and time.monotonic() - t1 < 1.0:
            time.sleep(0.002)
        print(f"  [{LABEL}] set_stop -> sim brake mode: {(time.monotonic() - t1) * 1000:.1f} ms", flush=True)
        self.assertEqual(self.sim.mode, H.MOTOR_BRAKE)
        self.assertEqual(self.sim.ctl.integ, [0.0, 0.0])

    def test_speed_lease_expires_to_brake(self):
        self.link.set_speed(0.3, 0.3)                    # never refreshed: lease 0.3 s -> STOP heartbeat
        t0 = time.monotonic()
        seen_run = False
        while time.monotonic() - t0 < 1.5:
            seen_run |= self.sim.mode == H.MOTOR_RUN
            if seen_run and self.sim.mode == H.MOTOR_BRAKE:
                break
            time.sleep(0.002)
        print(f"\n  [{LABEL}] unrefreshed SPEED -> brake after {(time.monotonic() - t0) * 1000:.1f} ms", flush=True)
        self.assertTrue(seen_run)
        self.assertEqual(self.sim.mode, H.MOTOR_BRAKE)

    def test_link_loss_brakes(self):
        t0 = time.monotonic()
        while time.monotonic() - t0 < 0.5:
            self.link.set_speed(0.3, 0.3)
            time.sleep(0.05)
        self.link._stop.set()                            # heartbeat thread stops sending (simulated link loss)
        t1 = time.monotonic()
        while self.sim.mode != H.MOTOR_BRAKE and time.monotonic() - t1 < 1.5:
            time.sleep(0.002)
        dt = (time.monotonic() - t1) * 1000
        print(f"\n  [{LABEL}] heartbeat stopped -> sim brake: {dt:.1f} ms (hub limit 300 ms + loop)", flush=True)
        self.assertEqual(self.sim.mode, H.MOTOR_BRAKE)
        self.assertTrue(self.sim.motor[2] & H.R_LINK_LOST)
        self.assertLess(dt, 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)
