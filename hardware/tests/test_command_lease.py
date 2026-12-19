"""Command lease in HubLink + stale_timeout_s 0.5 candidate - SIMULATION, NOT A PHYSICAL PASS.

Laptop side (PerceptionFSM + HubLink) against the simulator hub_sim over localhost UDP. No COM port, Wi-Fi or
vehicle. Times printed here say nothing about real hardware. FSM code, firmware and the approved config are
unchanged; the 0.5 s value is tested with FsmConfig(stale_timeout_s=0.5), same as the new config copy
perception/config_card_candidate_laptop_stale05.yaml.

Run from the project root:  venv\\Scripts\\python -m unittest hardware.tests.test_command_lease -v
"""
import os
import sys
import time
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "laptop"))
sys.path.insert(0, ROOT)
import hub_link  # noqa: E402
import hub_sim   # noqa: E402
from perception.fsm import PerceptionFSM, FsmConfig, STOP, SAFE  # noqa: E402

SIM_CMD_PORT, LINK_DATA_PORT = 15205, 15206   # different from the other hardware tests
LABEL = "simulation, not a physical pass"
LEASE_S = 0.3


def report(name, value_ms):
    print(f"\n  [{LABEL}] {name}: {value_ms:.1f} ms", flush=True)


class LeaseCase(unittest.TestCase):
    lease = LEASE_S

    def setUp(self):
        self.sim = hub_sim.HubSim(laptop_addr=("127.0.0.1", LINK_DATA_PORT), cmd_port=SIM_CMD_PORT).start()
        self.link = hub_link.HubLink("127.0.0.1", cmd_port=SIM_CMD_PORT, data_port=LINK_DATA_PORT,
                                     bind_ip="127.0.0.1", drive_lease_s=self.lease).start()

    def tearDown(self):
        self.link.close()
        self.sim.close()

    def wait_for(self, cond, timeout=2.0, dt=0.002):
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            if cond():
                return True
            time.sleep(dt)
        return False


class TestLease(LeaseCase):
    def test_refreshed_drive_stays_drive(self):
        t0 = time.monotonic()
        while time.monotonic() - t0 < 1.0:           # refresh every 50 ms, lease 300 ms
            self.link.set_drive(120, 120)
            time.sleep(0.05)
        self.assertEqual(self.sim.motor[:2], (120, 120))

    def test_unrefreshed_drive_expires_to_stop(self):
        self.link.set_drive(120, 120)
        t_last = time.monotonic()
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)))
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (0, 0), timeout=2.0), "lease did not expire")
        dt = (time.monotonic() - t_last) * 1000
        report("last set_drive -> sim motors 0 (lease 300 ms)", dt)
        self.assertGreaterEqual(dt, LEASE_S * 1000 - 20)
        self.assertLess(dt, LEASE_S * 1000 + 300)

    def test_stop_is_latched_until_new_drive(self):
        self.link.set_drive(120, 120)
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)))   # DRIVE arrived first
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (0, 0), timeout=2.0))
        time.sleep(0.3)
        self.assertEqual(self.sim.motor[:2], (0, 0))
        self.link.set_drive(90, 90)                    # explicit new command re-arms the lease
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (90, 90)))

    def test_frozen_capture_loop_now_stops(self):
        """Known finding 2 (PROJECT_STATE): capture loop blocks, nobody calls tick() or set_drive()."""
        fsm = PerceptionFSM(FsmConfig())
        for _ in range(10):
            st, _ = fsm.update([], time.monotonic())
            self.assertEqual(st, SAFE)
            self.link.set_drive(120, 120)
            time.sleep(0.05)
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)))
        t_freeze = time.monotonic()                    # loop frozen from here: no more calls
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (0, 0), timeout=1.5), "still DRIVE")
        report("frozen loop -> sim motors 0", (time.monotonic() - t_freeze) * 1000)


class TestStale05(LeaseCase):
    """Stream loss with stale_timeout_s 0.5: loop alive, no frame -> tick() -> STOP -> heartbeat STOP."""

    def test_stream_loss_under_1s_with_stale_0_5(self):
        cfg = FsmConfig(stale_timeout_s=0.5)
        fsm = PerceptionFSM(cfg)
        for _ in range(10):
            st, _ = fsm.update([], time.monotonic())
            self.assertEqual(st, SAFE)
            self.link.set_drive(120, 120)
            time.sleep(0.05)
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)))
        t_last = time.monotonic()
        fsm.update([], t_last)
        dt = None
        while time.monotonic() - t_last < 2.0:
            st, _ = fsm.tick(time.monotonic())
            if st == STOP:
                self.link.set_stop()
            else:
                self.link.set_drive(120, 120)          # refresh while the FSM still allows DRIVE
            if self.sim.motor[:2] == (0, 0):
                dt = (time.monotonic() - t_last) * 1000
                break
            time.sleep(0.01)
        self.assertIsNotNone(dt, "no STOP after stream loss")
        report("last frame -> FSM stale 0.5 s STOP -> sim motors 0", dt)
        self.assertGreaterEqual(dt, 500)
        self.assertLess(dt, 1000)


if __name__ == "__main__":
    unittest.main()
