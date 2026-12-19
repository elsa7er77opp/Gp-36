"""Safety layer around the existing ControlPanel (tools/control_panel.py) - the latch logic is NOT re-implemented.

Rules (DESIGN.md, prompt "Safety and honesty"):
- Starts in STOP (ControlPanel starts latched).
- STOP latches from everywhere (ControlPanel.press_stop). RESUME = ControlPanel two-step action.
- A required source that goes stale or faults, a lost hub link or a dead worker -> press_stop(reason).
- DRIVE / SPEED are sent only when the hub is the simulator. For a real hub, the drive controls stay locked.
- The shown state is STOP whenever the latch is set, whatever perception says.
"""
from __future__ import annotations

import threading

DRIVE_LOCK_TEXT = "Locked - needs Ahmed's approval on the bench"

REASON_WORDS = {
    "start-up": "Started in STOP. Press RESUME when ready.",
    "button": "STOP pressed.",
    "space": "STOP pressed (Space).",
    "window-closed": "Window closed.",
}


class NullLink:
    """Stand-in when no hub is connected: STOP is the only command and it goes nowhere."""
    simulated = False

    def __init__(self):
        self.commands = []

    def set_stop(self):
        self.commands.append(("STOP", 0, 0))

    def set_drive(self, left, right):          # never reached: DriveGate refuses without a simulated hub
        raise RuntimeError("no hub connected")

    def set_speed(self, left, right):
        raise RuntimeError("no hub connected")


class Safety:
    def __init__(self, panel_cls, link=None, clock=None, gui_timeout_s: float = 0.5):
        """panel_cls = tools.control_panel.ControlPanel (passed in, so tests and the app use the same class)."""
        self._panel_cls = panel_cls
        self._clock = clock
        self._gui_timeout_s = gui_timeout_s
        self._lock = threading.Lock()
        self.link = link or NullLink()
        self.link_simulated = bool(getattr(self.link, "simulated", False))
        self.panel = self._make_panel(self.link)
        self.auto_reasons: list[str] = []
        self.perception_state = None      # SAFE / WARNING / STOP from the worker FSM, or None
        self.perception_reasons: list[str] = []

    def _make_panel(self, link):
        kw = {"gui_timeout_s": self._gui_timeout_s}
        if self._clock is not None:
            kw["clock"] = self._clock
        return self._panel_cls(link, **kw)

    # ----- link -----
    def attach_link(self, link, simulated: bool) -> None:
        """New hub link (real or simulated). Always comes back latched in STOP."""
        with self._lock:
            self.link = link
            self.link_simulated = bool(simulated)
            self.panel = self._make_panel(link)       # a new ControlPanel starts latched
            self.panel.press_stop("hub-connected")

    # ----- operator -----
    def stop(self, source: str = "button") -> None:
        self.panel.press_stop(source)

    def request_resume(self) -> None:
        self.panel.request_resume()

    def confirm_resume(self) -> bool:
        if self.auto_reasons:                     # cannot resume while a fault is still active
            self.panel.cancel_resume()
            self.panel.events.append((self.panel.clock(), "RESUME:refused-fault"))
            return False
        return self.panel.confirm_resume()

    def cancel_resume(self) -> None:
        self.panel.cancel_resume()

    def gui_beat(self) -> None:
        self.panel.gui_beat()

    # ----- automatic -----
    def fault(self, reason: str) -> None:
        """A required source / link / worker failed: latch STOP with the reason."""
        with self._lock:
            if reason not in self.auto_reasons:
                self.auto_reasons.append(reason)
        self.panel.press_stop(f"auto:{reason}")

    def clear_fault(self, reason: str) -> None:
        """The source is back. The latch stays set: RESUME is still needed."""
        with self._lock:
            if reason in self.auto_reasons:
                self.auto_reasons.remove(reason)

    def set_perception(self, state: str | None, reasons: list[str]) -> None:
        self.perception_state, self.perception_reasons = state, list(reasons or [])

    # ----- drive -----
    def drive_allowed(self) -> tuple[bool, str]:
        if not self.link_simulated:
            return False, DRIVE_LOCK_TEXT
        if self.panel.latched:
            return False, "STOP is latched"
        return True, "Simulated hub only"

    def drive(self, left: int, right: int) -> str:
        ok, why = self.drive_allowed()
        if not ok:
            self.link.set_stop()
            return "REFUSED"
        return self.panel.command("DRIVE", left, right, fsm_state=self.perception_state)

    # ----- display -----
    @property
    def latched(self) -> bool:
        return self.panel.latched

    def shown_state(self) -> tuple[str, str]:
        """(state, reason in words) for the screen."""
        if self.panel.latched:
            r = self.panel.latch_reason
            if r.startswith("auto:"):
                return "STOP", reason_text(r[5:])
            if r == "hub-connected":
                return "STOP", "Hub connected. Press RESUME when ready."
            return "STOP", REASON_WORDS.get(r, f"STOP: {r}")
        if self.auto_reasons:
            return "STOP", reason_text(self.auto_reasons[0])
        st = self.perception_state or "STOP"
        if self.perception_state is None:
            return "STOP", "No perception result yet."
        words = [reason_text(x) for x in self.perception_reasons if x.startswith(st)]
        if st == "SAFE":
            return st, "No hazard or object meets the WARNING or STOP rules."
        return st, words[0] if words else st.title()


def reason_text(r: str) -> str:
    """Short plain words for a reason code or an FSM reason like 'STOP: coco:person near (0.82)'."""
    fixed = {
        "camera-stale": "Camera picture is old.", "camera-fault": "Camera lost.",
        "worker-dead": "Detection worker stopped.", "worker-stale": "Detection is not answering.",
        "hub-stale": "Hub link lost.", "serial-stale": "Sensor board silent.", "serial-fault": "Sensor board lost.",
        "fsm-stale": "Perception input is old.",
    }
    if r in fixed:
        return fixed[r]
    if ":" in r and r.split(":", 1)[0] in ("SAFE", "WARNING", "STOP"):
        body = r.split(":", 1)[1].strip()
        if body == "stale input":
            return "Perception input is old."
        for lab in ("coco:", "hazard:"):
            body = body.replace(lab, "")
        body = body.replace("speed_bump", "speed bump").replace(" near ", " near the pod ")
        return body[:1].upper() + body[1:]
    return r
