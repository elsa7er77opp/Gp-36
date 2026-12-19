"""Bus: age, staleness, missing values stay missing, source health."""
from gp36station.core.bus import Bus, SourceInfo


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def make():
    c = FakeClock()
    b = Bus(c)
    b.register(SourceInfo("serial", "serial", simulated=True, state="live", stale_after_s=1.0))
    return b, c


def test_age_and_stale():
    b, c = make()
    b.put("serial", "serial.us_l", 42.0, t_src=1.0)
    c.t = 0.4
    r = b.read("serial.us_l")
    assert r.value == 42.0 and abs(r.age_s - 0.4) < 1e-9 and not r.stale and r.simulated
    c.t = 1.5
    assert b.read("serial.us_l").stale


def test_missing_is_none_not_last_value():
    b, c = make()
    b.put("serial", "serial.us_l", 42.0)
    c.t = 0.2
    b.put("serial", "serial.us_l", None)
    assert b.read("serial.us_l").value is None
    assert b.history("serial.us_l") == [(0.0, 42.0), (0.2, None)]


def test_never_seen_channel():
    b, _ = make()
    assert b.read("hub.vbat") is None


def test_health_goes_stale_and_back():
    b, c = make()
    b.put("serial", "serial.us_l", 1.0)
    c.t = 2.0
    went = b.refresh_health()
    assert [s.name for s in went] == ["serial"] and b.sources["serial"].state == "stale"
    b.put("serial", "serial.us_l", 1.0)
    b.refresh_health()
    assert b.sources["serial"].state == "live"
    assert any(e[2] == "stale" for e in b.events)


def test_history_window():
    b, c = make()
    for i in range(10):
        c.t = i
        b.put("serial", "x", i)
    assert [p[1] for p in b.history("x", 3, 5)] == [3, 4, 5]
