"""Phase 4 check: every guided test gives a CSV and a PDF from the demo sources, and mean / spread / error equal an
independent numpy calculation over the raw samples written into the CSV. SIMULATED sources only."""
import csv
import time

import numpy as np
import pytest

from gp36station.core import benchtests as bt
from gp36station.core.station import Station
from gp36station.sources.demo import FakeTest03Port


def wait(cond, timeout=10.0, qtbot=None):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        if qtbot is not None:
            qtbot.wait(50)
        else:
            time.sleep(0.05)
    return False


@pytest.fixture(scope="module")
def station(tmp_path_factory, root):
    from control_panel import ControlPanel
    st = Station(root, tmp_path_factory.mktemp("data"), ControlPanel, demo=True).start()
    st.start_demo(cam_port=18092, data_port=15416, cmd_port=15415,
                  serial_factory=lambda: FakeTest03Port(period_s=0.05))
    assert wait(lambda: all(st.bus.sources[n].state == "live" for n in ("serial", "hub")), 20)
    yield st
    st.close()


@pytest.fixture
def ctl(qapp, station):
    from gp36station.ui.backend import Backend
    from gp36station.ui.pages import TestsCtl
    b = Backend(station, {}, lambda d: None, demo=True)
    c = TestsCtl(b, station)
    yield c
    c._timer.stop()
    b._timer.stop()
    b._stat_timer.stop()


def run_all_steps(ctl, qtbot, seconds=0.8):
    for s in ctl.run.steps:
        s.seconds = seconds
    while ctl.i < len(ctl.run.steps):
        i = ctl.i
        ctl.sample()
        if ctl.run.kind == "encoder":
            qtbot.wait(int(seconds * 1000))
            ctl.sample()
        assert wait(lambda: ctl.i > i, 10, qtbot)


def raw_samples(csv_path):
    """step -> [values or None] from the raw part of the CSV (independent of the program's result dicts)."""
    out = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    k = rows.index(["step", "t_rx_s", "value"])
    for r in rows[k + 1:]:
        if len(r) == 3:
            out.setdefault(r[0], []).append(None if r[2] == "" else float(r[2]))
    return out, rows


def check_files(ctl):
    d = ctl.save()
    assert d, "save returned nothing"
    csv_p, png_p, pdf_p = ctl.saved
    assert csv_p.endswith(".csv") and pdf_p.endswith(".pdf")
    from pathlib import Path
    assert Path(csv_p).stat().st_size > 200
    pdf = Path(pdf_p).read_bytes()
    assert pdf.startswith(b"%PDF") and b"%%EOF" in pdf[-64:]
    assert "SIMULATED" in Path(d).name
    text = Path(csv_p).read_text(encoding="utf-8")
    assert "SIMULATED" in text
    return csv_p


def test_tape(ctl, qtbot):
    ctl.begin("tape", {"source": "serial"})
    assert ctl.run.simulated and len(ctl.run.steps) == 6
    run_all_steps(ctl, qtbot)
    csv_p = check_files(ctl)
    raw, rows = raw_samples(csv_p)
    assert set(raw) == {s.key for s in ctl.run.steps}
    for s in ctl.run.steps:
        vals = raw[s.key]
        good = np.array([v for v in vals if v is not None])
        r = ctl.run.results[s.key]
        assert r["n"] == len(good) and r["missing"] == len(vals) - len(good)
        # CSV raw values are written with 6 significant digits, so compare at that precision
        assert r["mean"] == pytest.approx(good.mean(), abs=1e-3)
        assert r["sd"] == pytest.approx(good.std(ddof=1), abs=1e-3)
        assert r["error"] == pytest.approx(good.mean() - s.ref, abs=1e-3)
        assert r["within_limit"] == (abs(good.mean() - s.ref) <= 6.0)
    # the printed summary rows agree with the numbers too (2 decimals)
    summ = {r[0]: r for r in rows if r and r[0] in raw and len(r) == 11}
    for key, r in summ.items():
        good = np.array([v for v in raw[key] if v is not None])
        assert float(r[2]) == pytest.approx(good.mean(), abs=0.006)
        assert float(r[3]) == pytest.approx(good.std(ddof=1), abs=0.006)


def test_zero_offset(ctl, qtbot):
    ctl.begin("zero", {"source": "serial"})
    run_all_steps(ctl, qtbot)
    csv_p = check_files(ctl)
    raw, _ = raw_samples(csv_p)
    for s in ctl.run.steps:
        res = ctl.run.results[s.key]
        for k, e in (("ax", 0.0), ("ay", 0.0), ("az", 1.0), ("gx", 0.0), ("gy", 0.0), ("gz", 0.0)):
            vals = raw.get(f"{s.key}.{k}", [])
            good = np.array([v for v in vals if v is not None])
            if len(good) == 0:
                assert res[k]["mean"] is None
                continue
            assert res[k]["mean"] == pytest.approx(good.mean(), abs=1e-4)
            assert res[k]["offset"] == pytest.approx(good.mean() - e, abs=1e-4)
            if len(good) > 1:
                assert res[k]["sd"] == pytest.approx(good.std(ddof=1), abs=1e-4)


def test_tilt(ctl, qtbot):
    ctl.begin("tilt", {"source": "serial", "angles": "0, 5"})
    run_all_steps(ctl, qtbot)
    csv_p = check_files(ctl)
    raw, _ = raw_samples(csv_p)
    for s in ctl.run.steps:
        good = np.array([v for v in raw[s.key] if v is not None])
        r = ctl.run.results[s.key]
        assert r["mean"] == pytest.approx(good.mean(), abs=1e-3)
        assert r["error"] == pytest.approx(good.mean() - s.ref, abs=1e-3)


def test_encoder(ctl, qtbot):
    ctl.begin("encoder", {"source": "serial", "turns": "2", "expected": "20"})
    run_all_steps(ctl, qtbot)
    csv_p = check_files(ctl)
    raw, _ = raw_samples(csv_p)
    for s in ctl.run.steps:
        start, end = raw[s.key]
        r = ctl.run.results[s.key]
        assert r["delta"] == int(end) - int(start)
        assert r["per_turn"] == pytest.approx((end - start) / 2.0)
        assert r["error"] == pytest.approx((end - start) / 2.0 - 20.0)


def test_stats_against_numpy():
    rng = np.random.default_rng(36)
    for n in (2, 3, 10, 101):
        x = rng.normal(50, 3, n)
        vals = list(x) + [None, None]
        s = bt.stats(vals)
        assert s["n"] == n and s["missing"] == 2
        assert s["mean"] == pytest.approx(x.mean(), rel=1e-12)
        assert s["sd"] == pytest.approx(x.std(ddof=1), rel=1e-12)
        assert s["median"] == pytest.approx(np.median(x), rel=1e-12)
        assert s["range"] == pytest.approx(np.ptp(x), rel=1e-12)
        assert bt.iqr(list(x)) == pytest.approx(np.percentile(x, 75) - np.percentile(x, 25), rel=1e-12)
    assert bt.stats([None, None])["mean"] is None
    assert bt.stats([7.0])["sd"] == 0.0
    t = bt.tape_result([49.0, 51.0, 56.5, None], 50.0)
    assert t["error"] == pytest.approx(np.mean([49, 51, 56.5]) - 50) and t["within_limit"] is True
    assert bt.tape_result([57.0], 50.0)["within_limit"] is False
    p, r = bt.tilt_deg(0.0, 0.0, 1.0)
    assert p == pytest.approx(0) and r == pytest.approx(0)
    p, _ = bt.tilt_deg(-np.sin(np.radians(10)), 0.0, np.cos(np.radians(10)))
    assert p == pytest.approx(10.0)
    d = bt.delay_result([(1000, 880), (2000, 1870), (3000, None)])
    assert d["n"] == 2 and d["mean"] == pytest.approx(125.0)
