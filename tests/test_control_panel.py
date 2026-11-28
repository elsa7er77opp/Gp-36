"""tools/control_panel.py against the hub simulator - SIMULATION, NOT A PHYSICAL PASS (not A5 evidence).

Laptop side only: ControlPanel + HubLink talk to hardware/laptop/hub_sim.py over localhost UDP. No COM port, Wi-Fi,
hub board or vehicle. The printed times are simulation times on this laptop.

Run from the project root:  venv\\Scripts\\python -m unittest tests.test_control_panel -v
"""
import os
import sys
import threading
import time
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "hardware", "laptop"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import hub_link  # noqa: E402
import hub_sim   # noqa: E402
from control_panel import ControlPanel  # noqa: E402

SIM_CMD_PORT, LINK_DATA_PORT = 15305, 15306      # different from the other hardware tests
LABEL = "SIMULATED, not an A5 pass"
TIMES = {}


def report(name, value_ms):
    TIMES.setdefault(name, []).append(value_ms)
    print(f"\n  [{LABEL}] {name}: {value_ms:.1f} ms", flush=True)


class FakeLink:
    """Records calls; used where no UDP is needed."""
    def __init__(self):
        self.cmd = ("STOP", 0, 0)
        self.calls = []

    def set_stop(self):
        self.cmd = ("STOP", 0, 0)
        self.calls.append(self.cmd)

    def set_drive(self, left, right):
        self.cmd = ("DRIVE", left, right)
        self.calls.append(self.cmd)


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class TestLatchLogic(unittest.TestCase):
    """Pure logic, fake clock: latch, two-step resume, priority, GUI liveness."""

    def setUp(self):
        self.clk, self.link = Clock(), FakeLink()
        self.p = ControlPanel(self.link, gui_timeout_s=0.5, resume_confirm_s=5.0, clock=self.clk)
        self.p.gui_beat()

    def release(self):
        self.p.request_resume()
        self.assertTrue(self.p.confirm_resume())

    def test_starts_latched_and_refuses_drive(self):
        self.assertEqual(self.p.command("DRIVE", 100, 100), "LATCHED")
        self.assertEqual(self.link.cmd, ("STOP", 0, 0))

    def test_resume_needs_both_steps(self):
        self.assertFalse(self.p.confirm_resume())               # confirm without request
        self.assertTrue(self.p.latched)
        self.p.request_resume()                                  # request without confirm
        self.assertEqual(self.p.command("DRIVE", 100, 100), "LATCHED")
        self.clk.t += 6.0                                        # confirm too late
        self.assertFalse(self.p.confirm_resume())
        self.assertTrue(self.p.latched)
        self.p.request_resume()
        self.p.cancel_resume()                                   # "No" in the dialog
        self.assertFalse(self.p.confirm_resume())
        self.release()
        self.assertEqual(self.link.cmd, ("STOP", 0, 0))          # resume itself never starts motion
        self.p.gui_beat()
        self.assertEqual(self.p.command("DRIVE", 100, 100), "DRIVE")

    def test_stop_has_priority_over_drive(self):
        self.release()
        self.p.gui_beat()
        self.assertEqual(self.p.command("DRIVE", 80, 80, "SAFE"), "DRIVE")
        self.p.press_stop("space-key")
        for _ in range(50):
            self.assertEqual(self.p.command("DRIVE", 200, 200, "SAFE"), "LATCHED")
        self.assertEqual(self.link.cmd, ("STOP", 0, 0))
        self.p.request_resume()                                  # STOP pressed again after the request
        self.p.press_stop("button")
        self.assertFalse(self.p.confirm_resume())

    def test_frozen_or_closed_gui_blocks_drive(self):
        self.release()
        self.p.gui_beat()
        self.clk.t += 0.6                                        # GUI did not beat for 0.6 s > 0.5 s
        self.assertEqual(self.p.command("DRIVE", 100, 100), "PANEL_STALE")
        self.assertEqual(self.link.cmd, ("STOP", 0, 0))
        self.p.gui_beat()
        self.assertEqual(self.p.command("DRIVE", 100, 100), "DRIVE")
        self.p.gui_close()
        self.assertTrue(self.p.latched)
        self.p.request_resume()
        self.assertFalse(self.p.confirm_resume())                # a closed window cannot resume
        self.assertEqual(self.p.command("DRIVE", 100, 100), "LATCHED")


class SimCase(unittest.TestCase):
    def setUp(self):
        self.sim = hub_sim.HubSim(laptop_addr=("127.0.0.1", LINK_DATA_PORT), cmd_port=SIM_CMD_PORT).start()
        self.link = hub_link.HubLink("127.0.0.1", cmd_port=SIM_CMD_PORT, data_port=LINK_DATA_PORT,
                                     bind_ip="127.0.0.1", drive_lease_s=0.3).start()
        self.panel = ControlPanel(self.link, gui_timeout_s=0.5)
        self._gui = threading.Event()
        self._fsm = threading.Event()
        self._threads = []

    def tearDown(self):
        self._gui.set()
        self._fsm.set()
        for t in self._threads:
            t.join(timeout=1)
        self.link.close()
        self.sim.close()

    def fake_gui(self, hz=10):
        """Stands in for the Tk refresh loop (gui_beat every 100 ms)."""
        def run():
            while not self._gui.is_set():
                self.panel.gui_beat()
                self._gui.wait(1 / hz)
        t = threading.Thread(target=run, daemon=True)
        t.start()
        self._threads.append(t)

    def fsm_drive(self, left=120, right=120, hz=20):
        """Stands in for the FSM / speed layer: keeps sending DRIVE at 20 Hz no matter what."""
        def run():
            while not self._fsm.is_set():
                self.panel.command("DRIVE", left, right, "SAFE")
                self._fsm.wait(1 / hz)
        t = threading.Thread(target=run, daemon=True)
        t.start()
        self._threads.append(t)

    def wait_for(self, cond, timeout=2.0, dt=0.001):
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < timeout:
            if cond():
                return time.perf_counter() - t0
            time.sleep(dt)
        return None

    def driving(self):
        self.fake_gui()
        self.fsm_drive()
        self.panel.request_resume()
        self.assertTrue(self.panel.confirm_resume())
        self.assertIsNotNone(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)), "hub never drove")
        time.sleep(0.2)


class TestStopOnSimHub(SimCase):
    def test_stop_press_reaches_hub(self):
        """STOP press -> hub sim motors (0, 0). Repeated 10 times; worst case printed."""
        worst = 0.0
        for _ in range(10):
            if self.panel.latched and not self._threads:
                self.driving()
            elif self.panel.latched:
                self.panel.request_resume()
                self.assertTrue(self.panel.confirm_resume())
                self.assertIsNotNone(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)))
                time.sleep(0.1)
            t0 = time.perf_counter()
            self.panel.press_stop("button")
            dt = self.wait_for(lambda: self.sim.motor[:2] == (0, 0), timeout=1.0)
            self.assertIsNotNone(dt, "hub did not stop within 1 s")
            report("STOP press -> hub (0,0)", dt * 1000)
            worst = max(worst, dt)
        report("STOP press -> hub (0,0), worst of 10", worst * 1000)
        self.assertLess(worst, 0.3)

    def test_latch_holds_while_drive_keeps_arriving(self):
        self.driving()
        self.panel.press_stop("button")
        self.assertIsNotNone(self.wait_for(lambda: self.sim.motor[:2] == (0, 0), timeout=1.0))
        bad = 0
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 1.5:          # FSM thread keeps sending DRIVE 120 at 20 Hz
            bad += self.sim.motor[:2] != (0, 0)
            time.sleep(0.005)
        self.assertEqual(bad, 0)
        self.assertEqual(self.panel.last["result"], "LATCHED")

    def test_resume_needs_explicit_action(self):
        self.fake_gui()
        self.fsm_drive()
        time.sleep(0.5)
        self.assertEqual(self.sim.motor[:2], (0, 0))   # starts latched
        self.panel.request_resume()
        time.sleep(0.5)
        self.assertEqual(self.sim.motor[:2], (0, 0))   # request alone does nothing
        self.assertTrue(self.panel.confirm_resume())
        self.assertIsNotNone(self.wait_for(lambda: self.sim.motor[:2] == (120, 120)))

    def test_frozen_panel_stops_hub(self):
        """GUI refresh stops (frozen window) while the FSM keeps sending DRIVE -> PANEL_STALE -> STOP."""
        self.driving()
        t0 = time.perf_counter()
        self._gui.set()                                 # freeze: no more gui_beat()
        dt = self.wait_for(lambda: self.sim.motor[:2] == (0, 0), timeout=2.0)
        self.assertIsNotNone(dt)
        report("panel frozen -> hub (0,0) (gui_timeout 500 ms)", dt * 1000)
        self.assertEqual(self.panel.last["result"], "PANEL_STALE")

    def test_program_crash_stops_hub_by_link_loss(self):
        """Whole laptop program dies (no STOP sent, heartbeats just end) -> hub LINK_LOST after 300 ms."""
        self.driving()
        self._fsm.set()
        self._gui.set()
        t0 = time.perf_counter()
        self.link._stop.set()                           # kill the heartbeat thread without a last STOP
        dt = self.wait_for(lambda: self.sim.motor[:2] == (0, 0), timeout=2.0)
        self.assertIsNotNone(dt)
        report("program crash -> hub (0,0) by lease/LINK_LOST", dt * 1000)
        self.assertTrue(self.sim.motor[2] & (hub_sim.R_LINK_LOST | hub_sim.R_CMD_STOP))


class TestWindow(unittest.TestCase):
    """Smoke test of the Tk window: STOP button and Space key latch; closing the window latches."""

    def test_window_buttons(self):
        try:
            import tkinter  # noqa: F401
            from control_panel import PanelWindow
            link = FakeLink()
            p = ControlPanel(link)
            w = PanelWindow(p)
        except Exception as e:  # no display
            self.skipTest(f"Tk not available: {e}")
        w.root.update()
        p.request_resume()
        self.assertTrue(p.confirm_resume())
        w.stop_btn.invoke()
        self.assertTrue(p.latched)
        self.assertEqual(p.latch_reason, "button")
        w.root.update()
        self.assertIn("STOP LATCHED", w.latch_lbl.cget("text"))
        w.close()
        self.assertTrue(p.gui_closed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
