"""2026-12-18 station update: battery percent (copy of the hub firmware table), hub STOP reasons in words, IMU MISSING
events, the demo hub parts, the one-button connect, and the ESP32-CAM chunked MJPEG stream.
Unit tests and SIMULATED sources only: no COM port, no real hub, no real camera."""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np
import pytest

from gp36station.core.bus import Bus
from gp36station.core.hubinfo import (CELL_MV, CELL_PCT, ImuWatch, batt_percent, battery_view, hub_state_text,
                                      reason_words)
from gp36station.sources import demo
from gp36station.sources.camera import MjpegCamera


def wait(cond, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


# ---------- battery: same numbers as battPercent() in esp32_devkit_hub.ino ----------
def test_firmware_table_points():
    # the table as written in the firmware (esp32_devkit_hub.ino lines 263-264)
    assert CELL_MV == (3300, 3600, 3700, 3750, 3800, 3900, 4000, 4100, 4200)
    assert CELL_PCT == (0, 5, 12, 25, 40, 65, 80, 90, 100)
    for mv, p in zip(CELL_MV, CELL_PCT):
        assert batt_percent(2 * mv) == p            # pack = 2 cells


def test_firmware_integer_interpolation():
    # hand-worked with the firmware formula: c = packMv / 2; pct[i-1] + (c - cell[i-1]) * dpct / dcell (int)
    assert batt_percent(7880) == 71                 # c 3940: 65 + 40 * 15 / 100 = 65 + 6
    assert batt_percent(7941) == 75                 # c 3970 (integer /2): 65 + 70 * 15 / 100 = 65 + 10
    assert batt_percent(7300) == 8                  # c 3650: 5 + 50 * 7 / 100 = 5 + 3
    assert batt_percent(7450) == 18                 # c 3725: 12 + 25 * 13 / 50 = 12 + 6
    assert batt_percent(6000) == 0 and batt_percent(6600) == 0
    assert batt_percent(8400) == 100 and batt_percent(9000) == 100


def test_battery_view_dash_and_levels():
    for v in (None, float("nan"), 0.0, 4.9, 5.49):  # no hub / switch OFF (USB back-feed)
        assert battery_view(v) == {"text": "-", "volts": None, "pct": None, "level": "none"}
    assert battery_view(7.9)["level"] == "normal" and battery_view(7.9)["text"] == "7.9 V  72 %"  # c 3950: 65 + 7
    assert battery_view(7.45)["level"] == "warn"    # 18 % < 20
    assert battery_view(7.30)["level"] == "alert"   # 8 % < 10
    assert battery_view(5.5)["pct"] == 0 and battery_view(5.5)["level"] == "alert"


# ---------- hub STOP reasons ----------
def test_reason_words():
    assert hub_state_text(0x14) == "STOP: TF-Luna not connected, no command yet"
    assert hub_state_text(0x05) == "STOP: laptop STOP / no DRIVE, TF-Luna not connected"
    assert reason_words(0x02) == ["link lost"] and reason_words(0x08) == ["something closer than 50 cm"]
    assert hub_state_text(0) == "DRIVE allowed by the hub"
    assert hub_state_text(None) == "-"
    assert reason_words(0x40) == ["unknown bits 0x40"]


# ---------- IMU MISSING / back events ----------
def test_imu_watch_events():
    bus = Bus()
    w = ImuWatch(bus, "hub", back_after=3)
    t = 0.0
    for _ in range(5):
        w.sample("L", False, t); t += 0.005
    assert not bus.events                                    # present from the start: no event
    w.sample("L", True, 1.0)
    w.sample("L", True, 1.1)                                 # still missing: one event only
    w.sample("L", False, 1.2); w.sample("L", True, 1.3)      # flicker: stays MISSING
    for k in range(3):
        w.sample("L", False, 2.0 + k * 0.01)
    texts = [e[2] for e in bus.events]
    assert texts == ["IMU L MISSING", "IMU L back (missing 1.0 s)"], texts
    assert bus.events[0][0] == 1.0
    snap = w.snapshot()["L"]
    assert snap["missing"] is False and snap["drops"] == 1
    w.sample("R", True, 3.0)                                 # missing from the first sample (MPU not found at boot)
    assert w.snapshot()["R"]["missing"] is True and bus.events[-1][2] == "IMU R MISSING"


# ---------- demo hub wrapper (SIMULATED) ----------
class _Sock:
    def __init__(self):
        self.sent = []

    def sendto(self, data, addr):
        self.sent.append(data)
        return len(data)

    def close(self):
        pass


class _Sim:
    luna_cm = 300


def test_demo_hub_out_rewrites_vbat_luna_and_imu():
    from hub_link import parse_imu, parse_status
    assert demo.demo_vbat_mv(0) == 8400 and demo.demo_vbat_mv(150) == 7500 and demo.demo_vbat_mv(299.9) >= 6600
    sim, sock = _Sim(), _Sock()
    out = demo.DemoHubOut(sim, sock)
    status = "S," + ",".join(["1", "2", "1", "0", "0", "300", "1000", "5", "250", "-1", "30", "30", "0", "0",
                              "7600", "10", "1", "0", "-55"])
    out.t0 = time.monotonic() - 150.0                       # demo time 150 s: TF-Luna answers (150 % 20 = 10 < 12)
    out.sendto(status.encode(), None)
    s = parse_status(sock.sent[-1].decode())
    assert 7490 <= s["vbat_mv"] <= 7500 and sim.luna_cm == 300
    out.t0 = time.monotonic() - 15.0                         # 15 % 20 >= 12: TF-Luna silent
    out.sendto(status.encode(), None)
    assert sim.luna_cm == -1
    row = ["1000"] + ["0", "0", "4096", "0", "0", "0"] * 2
    imu = ("I,7,2," + ",".join(row + row)).encode()
    out.t0 = time.monotonic() - 27.0                         # 27 % 30 >= 26: left MPU missing
    out.sendto(imu, None)
    smp = parse_imu(sock.sent[-1].decode())
    assert len(smp) == 2 and all(x["axL"] is None and x["azR"] == 1.0 for x in smp)
    out.t0 = time.monotonic() - 5.0
    out.sendto(imu, None)
    assert parse_imu(sock.sent[-1].decode())[0]["azL"] == 1.0


def test_demo_station_shows_reasons_battery_and_imu_missing(tmp_path, root, panel_cls):
    from gp36station.core.station import Station
    st = Station(root, tmp_path, panel_cls, demo=True).start()
    try:
        sim = demo.start_hub_sim(root, data_port=15436, cmd_port=15435)
        st._hub_sim = sim
        sim.out.t0 = time.monotonic() - 25.0                 # left MPU drops 1 s from now, back 5 s from now
        st.connect_hub("127.0.0.1", simulated=True, data_port=15436, cmd_port=15435)
        assert wait(lambda: st.bus.read("hub.vbat") is not None, 10)
        v = st.bus.read("hub.vbat").value
        assert 6.6 <= v <= 8.4 and st.bus.read("hub.vbat").simulated
        assert wait(lambda: any(e[2] == "IMU L MISSING" for e in st.bus.events), 10)
        assert st.hub.imu_watch.snapshot()["L"]["missing"] is True
        assert st.hub.imu_watch.snapshot()["R"]["missing"] is False
        assert wait(lambda: any(e[2].startswith("IMU L back") for e in st.bus.events), 10)
        bits = st.bus.read("hub.reasons").value
        assert bits and hub_state_text(bits).startswith("STOP: ")
        assert st.safety.latched                              # nothing here releases STOP
    finally:
        st.close()


# ---------- one button: camera + hub at the remembered addresses, no COM port ----------
def test_connect_all_uses_remembered_addresses(qapp, tmp_path, root, panel_cls, monkeypatch):
    from gp36station.core.station import Station
    from gp36station.ui.backend import BENCH_CAMERA, BENCH_HUB, Backend
    st = Station(root, tmp_path, panel_cls, demo=False)
    calls = []
    monkeypatch.setattr(st, "connect_camera", lambda a, simulated=False: calls.append(("camera", a)))
    monkeypatch.setattr(st, "connect_hub", lambda ip, simulated=False: calls.append(("hub", ip)))
    monkeypatch.setattr(st, "connect_serial", lambda *a, **k: calls.append(("serial",)))
    saved = {}
    b = Backend(st, {}, lambda d: saved.update(d), demo=False)
    try:
        assert b.last_camera() == BENCH_CAMERA and b.last_hub() == BENCH_HUB
        b.connectCamera("127.0.0.1:8091")                    # a demo address is never picked by the one button
        b.connectCamera("172.20.10.9")
        b.connectHub("172.20.10.8")
        calls.clear()
        b.connectAll()
        assert calls == [("camera", "172.20.10.9"), ("hub", "172.20.10.8")]
        assert saved["hub_ip"] == "172.20.10.8" and saved["camera_addresses"][0] == "172.20.10.9"
        b._tick()
        assert b.snap["remember"] == {"camera": "172.20.10.9", "hub": "172.20.10.8"}
        bat = [r for r in b.snap["rows"] if r["key"] == "bat"][0]
        assert bat["value"] == "-" and bat["missing"]          # no hub -> dash
    finally:
        b._timer.stop()
        b._stat_timer.stop()


# ---------- ESP32-CAM: chunked MJPEG (the ESP32 httpd sends Transfer-Encoding: chunked) ----------
def _jpeg(i):
    img = np.full((48, 64, 3), (i * 40) % 255, np.uint8)
    cv2.putText(img, str(i), (5, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


class _ChunkedMjpeg(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    frames = [_jpeg(i) for i in range(6)]

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace;boundary=gp36frame")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        try:
            for k in range(200):
                jpg = self.frames[k % len(self.frames)]
                part = (b"\r\n--gp36frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                        + str(len(jpg)).encode() + b"\r\n\r\n" + jpg)
                # awkward chunk cuts: inside the header lines and inside the JPEG (like the ESP32 httpd)
                cuts = [0, 7, 23, 41, 60 + k % 13, len(part) // 2, len(part)]
                for a, c in zip(cuts, cuts[1:]):
                    if c > a:
                        self.wfile.write(f"{c - a:X}\r\n".encode() + part[a:c] + b"\r\n")
                self.wfile.flush()
                time.sleep(0.02)
            self.wfile.write(b"0\r\n\r\n")
        except OSError:
            pass


def test_camera_reads_chunked_mjpeg():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _ChunkedMjpeg)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    bus = Bus()
    cam = MjpegCamera(bus, f"127.0.0.1:{srv.server_address[1]}", simulated=True)
    got = []
    cam.subscribers.append(got.append)
    cam.start()
    try:
        assert wait(lambda: len(got) >= 12, 10), [e[2] for e in bus.events]
        assert all(f.w == 64 and f.h == 48 for f in got)
        assert [f.jpeg for f in got[:6]] == _ChunkedMjpeg.frames      # exact bytes, no chunk-size lines inside
        assert not any("bad JPEG" in e[2] for e in bus.events)
    finally:
        cam.close()
        srv.shutdown()
        srv.server_close()
