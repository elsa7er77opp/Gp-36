"""Tests for the laptop-side hub link. Software/simulation only - not hardware evidence.

Run from the project root:  venv\\Scripts\\python -m unittest hardware.tests.test_hub_link -v
"""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "laptop"))
import hub_link  # noqa: E402
import hub_sim   # noqa: E402

SIM_CMD_PORT, LINK_DATA_PORT = 15005, 15006


class TestParsing(unittest.TestCase):
    def test_status_roundtrip(self):
        line = "S,10,123456,0,120,120,250,900,8,200,-1,30,60,5,7,7650,40,99,0,-60"
        s = hub_link.parse_status(line)
        self.assertEqual(s["luna_cm"], 250)
        self.assertEqual(s["us_r_cm"], -1)
        self.assertEqual(s["vbat_mv"], 7650)
        self.assertIsNone(hub_link.parse_status("S,1,2,3"))
        self.assertIsNone(hub_link.parse_status("S," + ",".join(["x"] * 19)))

    def test_imu_units_and_missing(self):
        vals = [1000, 4096, 0, -4096, 655, 0, 0, -32768, 0, 0, 0, 0, 0]
        samples = hub_link.parse_imu("I,3,1," + ",".join(map(str, vals)))
        self.assertEqual(len(samples), 1)
        self.assertAlmostEqual(samples[0]["axL"], 1.0)
        self.assertAlmostEqual(samples[0]["azL"], -1.0)
        self.assertAlmostEqual(samples[0]["gxL"], 10.0, places=6)
        self.assertIsNone(samples[0]["axR"])
        self.assertIsNone(hub_link.parse_imu("I,3,2," + ",".join(map(str, vals))))   # wrong count

    def test_reason_names(self):
        self.assertEqual(hub_link.reason_names(2 | 4), ["LINK_LOST", "LUNA_STALE"])


class TestClockSync(unittest.TestCase):
    def test_offset_from_min_rtt(self):
        cs = hub_link.ClockSync()
        offset = 5_000_000
        # Ping 1: slow, asymmetric (bad sample). Ping 2: fast and symmetric (good sample).
        cs.add(0, 0 + offset + 9000, 0 + offset + 9100, 10000)
        cs.add(100000, 100000 + offset + 500, 100000 + offset + 600, 101100)
        self.assertEqual(cs.best_rtt_us, 1000)
        self.assertEqual(cs.offset_us, offset)   # symmetric 500 us each way -> exact offset

    def test_wraparound(self):
        cs = hub_link.ClockSync()
        self.assertEqual(cs.unwrap(2**32 - 10), 2**32 - 10)
        self.assertEqual(cs.unwrap(5), 2**32 + 5)

    def test_esp_to_laptop_across_wraps(self):
        # Simulated clocks only (P2.2, review/stage61/ESP_US_NOTE.md): ESP = (laptop + off) mod 2^32.
        W, off = 2**32, 1_000_000
        cs = hub_link.ClockSync()
        self.assertIsNone(cs.esp_to_laptop_us(123))          # no sync yet
        t = W - 3_000_000                                      # laptop clock already past 2^32 us
        for _ in range(20):                                    # pings every 600 s for 3.2 h -> 3 ESP wraps
            e = (t + off) % W
            cs.add(t, e + 100, e + 200, t + 300)
            for dt in (-60_000_000, 0, 50_000):                # reading before / at / after this ping
                self.assertEqual(cs.esp_to_laptop_us((t + dt + off) % W), t + dt)
            t += 600_000_000
        self.assertEqual(cs._wraps, 3)                       # first wrap 2 s after start
        # a reading from just before the wrap, converted after a ping just after the wrap
        cs2 = hub_link.ClockSync()
        t0 = W - off - 1_000                                   # ESP at 2^32 - 1000 us
        cs2.add(t0, (t0 + off) % W, (t0 + off) % W, t0)
        cs2.add(t0 + 5_000, (t0 + 5_000 + off) % W, (t0 + 5_000 + off) % W, t0 + 5_000)
        self.assertEqual(cs2._wraps, 1)
        self.assertEqual(cs2.esp_to_laptop_us((t0 + 500 + off) % W), t0 + 500)


class TestWithSimulator(unittest.TestCase):
    """End-to-end over localhost UDP against hub_sim (simulation of the protocol and fail-safe rule)."""

    def setUp(self):
        self.sim = hub_sim.HubSim(laptop_addr=("127.0.0.1", LINK_DATA_PORT), cmd_port=SIM_CMD_PORT).start()
        self.link = hub_link.HubLink("127.0.0.1", cmd_port=SIM_CMD_PORT, data_port=LINK_DATA_PORT,
                                     bind_ip="127.0.0.1").start()

    def tearDown(self):
        self.link.close()
        self.sim.close()

    def wait_for(self, cond, timeout=2.0):
        t_end = time.monotonic() + timeout
        while time.monotonic() < t_end:
            if cond():
                return True
            time.sleep(0.01)
        return False

    def test_default_heartbeat_is_stop(self):
        self.assertTrue(self.wait_for(lambda: self.link.latest() is not None))
        self.assertTrue(self.wait_for(lambda: self.link.latest()["reasons"] == hub_sim.R_CMD_STOP))
        self.assertEqual(self.sim.motor[:2], (0, 0))

    def test_drive_then_link_loss_stops(self):
        self.link.set_drive(150, 150)
        self.assertTrue(self.wait_for(lambda: self.sim.motor == (150, 150, 0)))
        # Laptop program stops sending: the hub side must stop by itself (simulated A5 behaviour).
        self.link._stop.set()
        t0 = time.monotonic()
        self.assertTrue(self.wait_for(lambda: self.sim.motor[2] & hub_sim.R_LINK_LOST, timeout=1.0))
        self.assertLess(time.monotonic() - t0, 1.0)

    def test_local_range_stop(self):
        self.sim.luna_cm = 40
        self.link.set_drive(120, 120)
        self.assertTrue(self.wait_for(lambda: self.sim.motor[2] & hub_sim.R_LOCAL_RANGE))
        self.assertEqual(self.sim.motor[:2], (0, 0))

    def test_imu_and_clock_sync(self):
        self.assertTrue(self.wait_for(lambda: len(self.link.state.imu) >= 10))
        self.assertAlmostEqual(self.link.state.imu[-1]["azL"], 1.0)
        self.assertTrue(self.wait_for(lambda: self.link.sync.offset_us is not None, timeout=3.0))
        # The simulated micros() is (laptop_us + offset) % 2**32 while the laptop clock (perf_counter, time since
        # boot on Windows) is not wrapped, so the measured offset equals sim.offset only modulo 2**32 once laptop
        # uptime exceeds ~71.6 min. Compare the wrap-aware difference (same 2000 us limit).
        err = abs((self.link.sync.offset_us - self.sim.offset + 2**31) % 2**32 - 2**31)
        self.assertLess(err, 2000)   # localhost only; real Wi-Fi offset error must be measured on hardware


if __name__ == "__main__":
    unittest.main()
