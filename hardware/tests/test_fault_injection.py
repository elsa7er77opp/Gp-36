"""P3.1 software fault-injection tests (stream, sensor, link loss) - SIMULATION, NOT A PHYSICAL PASS.

Laptop side (PerceptionFSM + HubLink) against the existing simulator hub_sim (copy of the firmware fail-safe
rule) over localhost UDP. No COM port, no Wi-Fi, no vehicle. Measured times printed here say nothing about
real hardware, Wi-Fi or vehicle stopping (AGENTS.md). Nothing in the FSM, thresholds or firmware is changed.

Run from the project root:  venv\\Scripts\\python -m unittest hardware.tests.test_fault_injection -v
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

SIM_CMD_PORT, LINK_DATA_PORT = 15105, 15106   # different from test_hub_link (15005/15006)
LABEL = "simulation, not a physical pass"


def report(name, value_ms):
    print(f"\n  [{LABEL}] {name}: {value_ms:.1f} ms", flush=True)


class TestDecideFaults(unittest.TestCase):
    """Deterministic checks of the copied fail-safe rule (hub_sim.decide = hub_logic.h hub_decide)."""

    def drive(self, now, last_cmd=0, last_luna=0, luna=300, us=(250, -1), have_luna=True):
        return hub_sim.decide(now, True, last_cmd, True, 120, 120, have_luna, last_luna, luna, us[0], us[1])

    def test_link_loss_boundary(self):
        self.assertEqual(self.drive(300, last_luna=300)[2], 0)                       # 300 ms: still OK
        l, r, why = self.drive(301, last_luna=301)
        self.assertEqual((l, r), (0, 0))
        self.assertTrue(why & hub_sim.R_LINK_LOST)                                    # 301 ms: STOP

    def test_sensor_loss_stale_and_invalid(self):
        self.assertTrue(self.drive(301, last_cmd=301, last_luna=0)[2] & hub_sim.R_LUNA_STALE)
        self.assertTrue(self.drive(10, last_cmd=10, last_luna=10, luna=-1)[2] & hub_sim.R_LUNA_STALE)
        self.assertTrue(self.drive(10, last_cmd=10, have_luna=False)[2] & hub_sim.R_LUNA_STALE)

    def test_boot_without_command_stops(self):
        self.assertEqual(hub_sim.decide(5, False, 0, False, 0, 0, True, 5, 300, 250, -1), (0, 0, hub_sim.R_BOOT))


class SimCase(unittest.TestCase):
    def setUp(self):
        self.sim = hub_sim.HubSim(laptop_addr=("127.0.0.1", LINK_DATA_PORT), cmd_port=SIM_CMD_PORT).start()
        self.link = hub_link.HubLink("127.0.0.1", cmd_port=SIM_CMD_PORT, data_port=LINK_DATA_PORT,
                                     bind_ip="127.0.0.1").start()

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

    def start_driving(self):
        self.link.set_drive(120, 120)
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)))


class TestLinkLossSim(SimCase):
    def test_heartbeat_stops_link_lost_within_1s(self):
        self.start_driving()
        self.link._stop.set()                       # laptop program stops sending (crash / Wi-Fi gone)
        t0 = time.monotonic()
        self.assertTrue(self.wait_for(lambda: self.sim.motor[2] & hub_sim.R_LINK_LOST, timeout=1.0))
        dt = (time.monotonic() - t0) * 1000
        report("heartbeat stopped -> sim LINK_LOST STOP", dt)
        self.assertEqual(self.sim.motor[:2], (0, 0))
        self.assertLess(dt, 1000)

    def test_commanded_stop_reaches_sim(self):
        self.start_driving()
        self.link.set_stop()
        self.assertTrue(self.wait_for(lambda: self.sim.motor[2] & hub_sim.R_CMD_STOP))
        self.assertEqual(self.sim.motor[:2], (0, 0))


class TestSensorLossSim(SimCase):
    def test_range_sensor_invalid_stops(self):
        self.start_driving()
        t0 = time.monotonic()
        self.sim.luna_cm = -1                       # TF-Luna reading lost / invalid
        self.assertTrue(self.wait_for(lambda: self.sim.motor[2] & hub_sim.R_LUNA_STALE, timeout=1.0))
        report("range reading invalid -> sim LUNA_STALE STOP", (time.monotonic() - t0) * 1000)
        self.assertEqual(self.sim.motor[:2], (0, 0))
        # laptop sees the STOP reason in the status packets
        self.assertTrue(self.wait_for(lambda: (self.link.latest() or {}).get("reasons", 0) & hub_sim.R_LUNA_STALE))


class TestStreamLossSim(SimCase):
    """Camera stream loss on the laptop: FSM tick() -> STOP -> heartbeat STOP -> sim motors 0."""

    def run_chain_until_stop(self, frames=10, frozen=False, limit_s=2.0):
        fsm = PerceptionFSM(FsmConfig())
        for _ in range(frames):                     # healthy frames, nothing in view -> SAFE -> DRIVE
            st, _ = fsm.update([], time.monotonic())
            self.assertEqual(st, SAFE)
            self.link.set_drive(120, 120)
            time.sleep(0.05)
        self.assertTrue(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)))
        t_last = time.monotonic()                   # last frame: the FSM gets exactly this time stamp
        fsm.update([], t_last)
        while time.monotonic() - t_last < limit_s:
            if not frozen:                          # loop alive, cap.read() returns no frame -> tick()
                st, _ = fsm.tick(time.monotonic())
                if st == STOP:
                    self.link.set_stop()
            if self.sim.motor[:2] == (0, 0):
                return (time.monotonic() - t_last) * 1000
            time.sleep(0.01)
        return None

    def test_stream_loss_stops_via_fsm(self):
        dt = self.run_chain_until_stop()
        self.assertIsNotNone(dt, "no STOP after stream loss")
        report("last frame -> FSM stale STOP -> sim motors 0", dt)
        # FSM stale_timeout_s is 1.0 s in all configs, so this chain is > 1 s by design (see review/stage61/FAULT_INJECTION.md).
        # >= not >: Windows monotonic clock steps are ~15.6 ms, so a just-over-1 s gap can read as 1000.0 ms.
        self.assertGreaterEqual(dt, FsmConfig().stale_timeout_s * 1000)
        self.assertLess(dt, FsmConfig().stale_timeout_s * 1000 + 300)

    def test_known_gap_frozen_loop_keeps_driving(self):
        """Documents known finding 2 (PROJECT_STATE): if cap.read() blocks, nobody calls tick() while the
        HubLink heartbeat thread keeps repeating DRIVE, so the hub never sees LINK_LOST. Expected to change
        when a watchdog is added (needs a go-ahead)."""
        dt = self.run_chain_until_stop(frozen=True, limit_s=1.5)
        self.assertIsNone(dt)
        self.assertEqual(self.sim.motor[:2], (120, 120))
        print(f"\n  [{LABEL}] frozen capture loop: still DRIVE after 1500 ms (known gap)", flush=True)


if __name__ == "__main__":
    unittest.main()
