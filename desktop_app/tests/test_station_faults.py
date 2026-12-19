"""Killing each source ends in STOP (phase 2 check). Uses its own ports so it can run beside a running demo.
SIMULATED sources only (HubSim, fake serial feed, fake camera process)."""
import time

import pytest

from gp36station.core.station import Station
from gp36station.sources.demo import FakeTest03Port


def wait(cond, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


@pytest.fixture
def station(tmp_path, root, panel_cls):
    st = Station(root, tmp_path, panel_cls, demo=True).start()
    feed = {}

    def factory():
        feed["port"] = FakeTest03Port(period_s=0.1)
        return feed["port"]
    st.start_demo(cam_port=18091, data_port=15406, cmd_port=15405, serial_factory=factory)
    assert wait(lambda: all(st.bus.sources[n].state == "live" for n in ("camera", "serial", "hub")), 15)
    st.safety.request_resume()
    assert st.safety.confirm_resume() and not st.safety.latched
    st._feed = feed
    yield st
    st.close()


def released(st):
    st.safety.request_resume()
    return st.safety.confirm_resume()


def test_camera_killed_gives_stop(station):
    station._demo_procs[0].kill()
    assert wait(lambda: station.safety.latched, 5)
    assert station.safety.shown_state()[0] == "STOP"
    assert any(r.startswith("camera-") for r in station.safety.auto_reasons)


def test_serial_cut_gives_stop(station):
    station._feed["port"].closed = True          # readline() raises from now on (cable pulled)
    assert wait(lambda: station.safety.latched, 5)
    assert any(r.startswith("serial-") for r in station.safety.auto_reasons)


def test_hub_sim_killed_gives_stop(station):
    station._hub_sim.close()
    assert wait(lambda: station.safety.latched, 5)
    assert "hub-stale" in station.safety.auto_reasons
    assert not released(station)                 # cannot resume while the hub is gone


def test_disconnect_latches_stop_but_is_not_a_fault(station):
    """Review decision D8: taking a source away on purpose latches STOP (no driving on old data),
    but leaves no fault, so the normal two-step RESUME works."""
    station.disconnect("serial")
    time.sleep(1.5)
    assert station.safety.latched
    assert not any(r.startswith("serial-") for r in station.safety.auto_reasons)
