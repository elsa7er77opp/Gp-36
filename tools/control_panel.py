"""control_panel.py - operator STOP screen for the GP36 pod (owner decision 2026-11-26: no physical E-stop on the pod,
the stop is on the control screen). New module; detect_stream.py, hub_link.py, fsm.py and configs are NOT changed.

Stops available to the remote operator, in priority order:
  1. on-screen STOP (big red button or the Space key) -> LATCHES STOP through HubLink.set_stop();
  2. automatic STOP on link loss (hub LINK_LOST after 300 ms without a command, laptop stale timeout, drive lease);
  3. the hard-wired enable loop in the pod-to-vehicle connector (connector unplugged = motors disabled).

Rules implemented here:
- The panel STARTS LATCHED. RESUME needs a deliberate two-step action (RESUME button, then "Yes" in a confirmation
  dialog within RESUME_CONFIRM_S); it never happens automatically.
- STOP has priority over any FSM/drive command: while latched every command() call is turned into set_stop().
- The GUI refreshes a heartbeat. If the window is closed or frozen (heartbeat older than gui_timeout_s), command()
  refuses DRIVE and sends STOP. If the whole program dies, HubLink heartbeats stop and the hub stops by LINK_LOST.
  Use HubLink(drive_lease_s=...) as well, so a DRIVE that is not refreshed expires on the laptop side too.

SIMULATION ONLY so far (tests/test_control_panel.py uses hardware/laptop/hub_sim.py). Driving a real vehicle is a
hardware action and needs Ahmed's approval (AGENTS.md); this file does not make that decision.

Run (simulated hub on this laptop, no hardware):  venv\\Scripts\\python tools\\control_panel.py --sim
"""
from __future__ import annotations

import argparse
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hardware", "laptop"))
from hub_link import HubLink, reason_names  # noqa: E402

RESUME_CONFIRM_S = 5.0


class ControlPanel:
    """GUI-independent STOP latch between the FSM/drive logic and HubLink. Thread-safe."""

    def __init__(self, link, gui_timeout_s: float = 0.5, resume_confirm_s: float = RESUME_CONFIRM_S,
                 clock=time.monotonic):
        self.link = link
        self.gui_timeout_s = gui_timeout_s
        self.resume_confirm_s = resume_confirm_s
        self.clock = clock
        self._lock = threading.Lock()
        self.latched = True                 # start in STOP; the operator must RESUME deliberately
        self.latch_reason = "start-up"
        self._resume_armed_t = None
        self._gui_t = None                  # None = no GUI attached yet (commands are refused until it beats)
        self.gui_closed = False
        self.last = {"mode": "STOP", "left": 0, "right": 0, "fsm_state": None, "result": "LATCHED", "t": None}
        self.events = []                    # (time, event) for logs and tests
        link.set_stop()

    # ----- operator actions -----
    def press_stop(self, source: str = "button") -> None:
        with self._lock:
            self.latched = True
            self.latch_reason = source
            self._resume_armed_t = None
            self.events.append((self.clock(), f"STOP:{source}"))
        self.link.set_stop()                # outside the lock; HubLink has its own lock

    def request_resume(self) -> None:
        """Step 1 of RESUME (button). Does not release anything by itself."""
        with self._lock:
            if self.latched:
                self._resume_armed_t = self.clock()
                self.events.append((self._resume_armed_t, "RESUME:requested"))

    def confirm_resume(self) -> bool:
        """Step 2 of RESUME (confirmation dialog). Works only shortly after step 1."""
        with self._lock:
            t = self.clock()
            ok = (self.latched and self._resume_armed_t is not None
                  and t - self._resume_armed_t <= self.resume_confirm_s and not self.gui_closed)
            self._resume_armed_t = None
            if ok:
                self.latched = False
                self.latch_reason = ""
            self.events.append((t, "RESUME:confirmed" if ok else "RESUME:refused"))
        self.link.set_stop()                # resuming never starts motion by itself; the next command() decides
        return ok

    def cancel_resume(self) -> None:
        with self._lock:
            self._resume_armed_t = None

    # ----- GUI liveness -----
    def gui_beat(self) -> None:
        with self._lock:
            self._gui_t = self.clock()

    def gui_close(self) -> None:
        with self._lock:
            self.gui_closed = True
        self.press_stop("window-closed")

    def gui_alive(self) -> bool:
        with self._lock:
            return self._gui_alive_locked()

    def _gui_alive_locked(self) -> bool:
        return (not self.gui_closed and self._gui_t is not None
                and self.clock() - self._gui_t <= self.gui_timeout_s)

    # ----- drive path (called by the FSM / speed layer) -----
    def command(self, mode: str, left: int = 0, right: int = 0, fsm_state: str | None = None) -> str:
        """Forward one drive decision. Returns DRIVE, STOP, LATCHED or PANEL_STALE (the last two send STOP)."""
        with self._lock:
            if self.latched:
                result = "LATCHED"
            elif not self._gui_alive_locked():
                result = "PANEL_STALE"
            elif mode != "DRIVE" or (left == 0 and right == 0):
                result = "STOP"
            else:
                result = "DRIVE"
            self.last = {"mode": mode, "left": int(left), "right": int(right), "fsm_state": fsm_state,
                         "result": result, "t": self.clock()}
        if result == "DRIVE":
            self.link.set_drive(left, right)
        else:
            self.link.set_stop()
        return result

    # ----- display -----
    def snapshot(self) -> dict:
        s = self.link.latest() if hasattr(self.link, "latest") else None
        age = self.link.status_age_s() if hasattr(self.link, "status_age_s") else None
        with self._lock:
            d = dict(self.last)
            d.update(latched=self.latched, latch_reason=self.latch_reason, gui_alive=self._gui_alive_locked())
        d["status_age_ms"] = None if age is None else round(age * 1000)
        if s:
            d.update(hub_reasons=reason_names(s["reasons"]), hub_motors=(s["mot_l"], s["mot_r"]),
                     vbat_v=s["vbat_mv"] / 1000.0, cmd_age_ms=s["cmd_age_ms"])
        return d


class PanelWindow:
    """Tkinter operator window. Must be created and run in ONE thread (run() blocks in mainloop)."""

    REFRESH_MS = 100
    STALE_LINK_MS = 300                     # same value as the hub LINK_LOST timeout (hub_logic.h)

    def __init__(self, panel: ControlPanel, title: str = "GP36 control - STOP"):
        import tkinter as tk
        from tkinter import messagebox
        self.tk, self.messagebox, self.panel = tk, messagebox, panel
        self.root = tk.Tk()
        self.root.title(title)
        self.root.geometry("520x430")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<space>", lambda e: self.stop("space-key"))
        self.stop_btn = tk.Button(self.root, text="STOP", font=("Arial", 44, "bold"), bg="#c62828", fg="white",
                                  activebackground="#8e0000", height=2, command=lambda: self.stop("button"))
        self.stop_btn.pack(fill="x", padx=12, pady=(12, 6))
        tk.Label(self.root, text="Space = STOP. RESUME needs the button AND a confirmation.",
                 font=("Arial", 9)).pack()
        self.latch_lbl = tk.Label(self.root, text="", font=("Arial", 16, "bold"))
        self.latch_lbl.pack(pady=4)
        self.info = tk.Label(self.root, text="", font=("Consolas", 11), justify="left", anchor="w")
        self.info.pack(fill="x", padx=12)
        self.resume_btn = tk.Button(self.root, text="RESUME ...", font=("Arial", 12), command=self.resume)
        self.resume_btn.pack(pady=8)
        self.root.after(0, self.refresh)

    def stop(self, source: str) -> None:
        self.panel.press_stop(source)

    def resume(self) -> None:
        self.panel.request_resume()
        ok = self.messagebox.askyesno("Confirm RESUME", "Release the STOP latch?\nThe vehicle may move on the next "
                                      "drive command.\nOnly if the area is clear.", default="no", parent=self.root)
        if ok:
            self.panel.confirm_resume()
        else:
            self.panel.cancel_resume()

    def refresh(self) -> None:
        self.panel.gui_beat()
        d = self.panel.snapshot()
        if d["latched"]:
            self.latch_lbl.config(text=f"STOP LATCHED ({d['latch_reason']})", fg="#c62828")
        else:
            self.latch_lbl.config(text="RUN ENABLED", fg="#2e7d32")
        age = d["status_age_ms"]
        link = "no data" if age is None else ("LOST" if age > self.STALE_LINK_MS else "OK")
        vb = d.get("vbat_v")
        self.info.config(text=(
            f"FSM state     : {d['fsm_state'] or '-'}\n"
            f"speed command : {d['mode']} L {d['left']} R {d['right']} -> {d['result']}\n"
            f"link          : {link}   data age {age if age is not None else '-'} ms\n"
            f"hub reasons   : {', '.join(d.get('hub_reasons', [])) or '-'}\n"
            f"hub motors    : {d.get('hub_motors', '-')}\n"
            f"battery       : {f'{vb:.2f} V' if vb is not None else '-'}"))
        self.root.after(self.REFRESH_MS, self.refresh)

    def close(self) -> None:
        self.panel.gui_close()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def start_panel_thread(panel: ControlPanel, title: str = "GP36 control - STOP") -> threading.Thread:
    """Run the window in its own daemon thread (for detect_stream.py, whose main thread runs OpenCV)."""
    def _run():
        try:
            PanelWindow(panel, title).run()
        finally:
            panel.gui_close()                # thread ended for any reason -> STOP latched
    t = threading.Thread(target=_run, name="control_panel", daemon=True)
    t.start()
    return t


def main() -> None:
    ap = argparse.ArgumentParser(description="GP36 operator STOP panel.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sim", action="store_true", help="simulated hub on 127.0.0.1 (no hardware)")
    g.add_argument("--esp-ip", help="real hub: STOP heartbeats only (hardware use needs Ahmed's approval)")
    a = ap.parse_args()
    sim = None
    if a.sim:
        sys.path.insert(0, os.path.join(ROOT, "hardware", "laptop"))
        from hub_sim import HubSim
        sim = HubSim().start()
        link = HubLink("127.0.0.1", drive_lease_s=0.5).start()
    else:
        link = HubLink(a.esp_ip, drive_lease_s=0.5).start()
    panel = ControlPanel(link)
    try:
        PanelWindow(panel, "GP36 control - STOP" + (" (SIMULATED HUB)" if sim else "")).run()
    finally:
        panel.press_stop("exit")
        link.close()
        if sim:
            sim.close()


if __name__ == "__main__":
    main()
