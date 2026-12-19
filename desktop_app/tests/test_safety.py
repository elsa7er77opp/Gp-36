"""Safety rules (prompt 'Safety and honesty') on the real ControlPanel class."""
from gp36station.core.safety import DRIVE_LOCK_TEXT, NullLink, Safety


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class SimLink(NullLink):
    simulated = True

    def set_drive(self, left, right):
        self.commands.append(("DRIVE", left, right))


def test_starts_in_stop(panel_cls):
    s = Safety(panel_cls)
    assert s.latched and s.shown_state()[0] == "STOP"
    assert s.link.commands[-1][0] == "STOP"


def test_resume_two_steps_and_timeout(panel_cls):
    c = Clock()
    s = Safety(panel_cls, clock=c)
    assert not s.confirm_resume()                 # step 2 without step 1
    s.request_resume()
    c.t += 6.0                                    # later than RESUME_CONFIRM_S (5 s)
    assert not s.confirm_resume() and s.latched
    s.request_resume()
    c.t += 1.0
    assert s.confirm_resume() and not s.latched


def test_fault_latches_and_blocks_resume(panel_cls):
    c = Clock()
    s = Safety(panel_cls, clock=c)
    s.request_resume(); s.confirm_resume()
    assert not s.latched
    s.fault("camera-stale")
    assert s.latched and s.shown_state() == ("STOP", "Camera picture is old.")
    s.request_resume()
    assert not s.confirm_resume()                 # fault still active
    s.clear_fault("camera-stale")
    assert s.latched                              # coming back does NOT release STOP
    s.request_resume()
    assert s.confirm_resume()


def test_drive_locked_on_real_or_no_hub(panel_cls):
    s = Safety(panel_cls)                         # no hub
    assert s.drive_allowed() == (False, DRIVE_LOCK_TEXT)
    real = NullLink()
    s.attach_link(real, simulated=False)
    s.request_resume(); s.confirm_resume()
    assert s.drive(100, 100) == "REFUSED" and all(cmd[0] == "STOP" for cmd in real.commands)


def test_drive_only_with_simulated_hub_and_released_latch(panel_cls):
    c = Clock()
    s = Safety(panel_cls, clock=c)
    link = SimLink()
    s.attach_link(link, simulated=True)
    assert s.drive(50, 50) == "REFUSED"          # still latched after attach
    s.request_resume(); s.confirm_resume()
    s.gui_beat()
    assert s.drive(50, 50) == "DRIVE" and link.commands[-1] == ("DRIVE", 50, 50)
    s.stop("space")
    assert s.drive(50, 50) == "REFUSED" and link.commands[-1][0] == "STOP"


def test_perception_shown_only_when_released(panel_cls):
    c = Clock()
    s = Safety(panel_cls, clock=c)
    s.set_perception("WARNING", ["WARNING: coco:person ahead (0.71)"])
    assert s.shown_state()[0] == "STOP"           # latched wins
    s.request_resume(); s.confirm_resume()
    assert s.shown_state() == ("WARNING", "Person ahead (0.71)")
    s.set_perception("STOP", ["STOP: coco:person near (0.82)"])
    assert s.shown_state() == ("STOP", "Person near the pod (0.82)")
