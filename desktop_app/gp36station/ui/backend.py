"""Bridge between the Station (no Qt) and QML. The UI thread only reads snapshots; all I/O runs in other threads."""
from __future__ import annotations

import math
import threading
import time
import traceback
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication

from .. import APP_NAME, __version__
from ..core.benchtests import tilt_deg
from ..core.hubinfo import battery_view, hub_state_text
from ..core.station import pct
from . import items

DEFAULT_ADDRESSES = ["192.168.4.1", "172.20.10.2"]
BENCH_CAMERA = "172.20.10.2"      # bench 2026-12-18 (iPhone hotspot): used only until an address is remembered
BENCH_HUB = "172.20.10.4"


def fmt(v, nd=1):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "-"
    return f"{v:.{nd}f}"


def age_txt(a):
    if a is None:
        return ""
    if a < 1:
        return f"{a * 1000:.0f} ms"
    return f"{a:.1f} s"


class Backend(QObject):
    snapChanged = Signal()
    settingsChanged = Signal()
    toast = Signal(str)
    frameReady = Signal(object)
    resultReady = Signal(object)
    stateFlash = Signal(str)
    portsChanged = Signal()

    def __init__(self, station, settings: dict, save_settings, demo: bool = False):
        super().__init__()
        self.st = station
        self._settings = settings
        self._save = save_settings
        self.demo = demo
        self._snap = {}
        self._last_state = None
        self._ports = []
        self._cam_stat = None
        self.frameReady.connect(self._on_frame_gui)
        self.resultReady.connect(self._on_result_gui)
        station.listeners_frame.append(lambda f: self.frameReady.emit(f))
        station.listeners_result.append(lambda r: self.resultReady.emit(r))
        items.PLOT_SOURCES["live"] = _LiveSource(station)
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        self._stat_timer = QTimer(self)
        self._stat_timer.setInterval(2000)
        self._stat_timer.timeout.connect(self._poll_cam_stat)
        self._stat_timer.start()
        self._tick()

    # ----- settings -----
    def _get_settings(self):
        return self._settings

    settings = Property("QVariantMap", _get_settings, notify=settingsChanged)

    @Slot(str, "QVariant")
    def setSetting(self, key, value):
        if hasattr(value, "toVariant"):
            value = value.toVariant()
        self._settings[key] = value
        try:
            self._save(self._settings)
        except OSError as e:
            self.toast.emit(f"Settings not saved: {e}")
        self.settingsChanged.emit()

    @Slot(str, result="QVariant")
    def setting(self, key):
        return self._settings.get(key)

    # ----- snapshot for QML (20 Hz) -----
    def _get_snap(self):
        return self._snap

    snap = Property("QVariantMap", _get_snap, notify=snapChanged)

    def _read(self, *channels):
        """First fresh reading of several channels (bench serial before hub). Returns (value, age, source, stale) or Nones."""
        first = None
        for ch in channels:                   # first channel in the given order that is fresh wins
            r = self.st.bus.read(ch)
            if r is None:
                continue
            if not r.stale:
                return r
            first = first or r
        return first

    def _row(self, key, label, r, unit, nd=1, scale=1.0, note=""):
        if r is None:
            return {"key": key, "label": label, "value": "-", "unit": unit, "source": "", "age": "", "stale": False,
                    "missing": True, "note": note or "no source"}
        v = None if r.value is None else r.value * scale
        return {"key": key, "label": label, "value": fmt(v, nd), "unit": unit, "source": r.source,
                "age": age_txt(r.age_s), "stale": bool(r.stale), "missing": v is None, "note": note,
                "sim": r.simulated}

    def _tick(self):
        st = self.st
        now = st.clock.now()
        try:
            self.st.safety.gui_beat()
            state, reason = st.safety.shown_state()
            res = st.result
            panel = st.safety.panel
            rows = [
                self._row("dl", "Distance left", self._read("serial.us_l", "hub.us_l"), "cm"),
                self._row("dr", "Distance right", self._read("serial.us_r", "hub.us_r"), "cm"),
            ]
            rows.append(self._speed_row())
            rows.append(self._tilt_row())
            n_haz = None if res is None else sum(1 for d in res["dets"] if d[0] == "hazard")
            n_obj = None if res is None else sum(1 for d in res["dets"] if d[0] == "coco")
            rows.append({"key": "hz", "label": "Hazards / objects", "value": "-" if res is None else f"{n_haz} / {n_obj}",
                         "unit": "", "source": "worker" if res else "", "age": "" if res is None else
                         age_txt(now - res["t_result"]), "stale": res is not None and now - res["t_result"] > 1.0,
                         "missing": res is None, "note": ""})
            cam = st.camera.stats() if st.camera else {"fps": None, "kb_frame": None}
            rows.append({"key": "fps", "label": "Camera rate", "value": fmt(cam["fps"]), "unit": "fps",
                         "source": "camera" if st.camera else "", "age": "", "stale": False,
                         "missing": cam["fps"] is None, "note": "measured on this laptop"})
            rows.append({"key": "det", "label": "Detection time", "value": "-" if res is None else
                         fmt(res["worker_ms"], 0), "unit": "ms", "source": "worker" if res else "", "age": "",
                         "stale": False, "missing": res is None, "note": ""})
            perf = st.perf(10.0)
            rows.append({"key": "lat", "label": "Frame to decision p95", "value": fmt(perf["a2_p95_ms"], 0),
                         "unit": "ms", "source": "worker" if perf["n"] else "", "age": "", "stale": False,
                         "missing": perf["a2_p95_ms"] is None, "note": "last 10 s, from laptop receive"})
            hub = self._hub_view(now)
            rows.append(self._battery_row(hub["battery"]))
            rows.append(self._hub_row(hub))
            ages = [s["age_s"] for s in st.bus.snapshot_sources(now) if s["state"] in ("live", "stale")
                    and s["age_s"] is not None]
            oldest = max(ages) if ages else None
            rows.append({"key": "age", "label": "Oldest data", "value": "-" if oldest is None else
                         (f"{oldest * 1000:.0f}" if oldest < 1 else f"{oldest:.1f}"),
                         "unit": "" if oldest is None else ("ms" if oldest < 1 else "s"), "source": "all", "age": "",
                         "stale": oldest is not None and oldest > 1.0, "missing": oldest is None, "note": ""})
            sources = st.bus.snapshot_sources(now)
            for s in sources:
                s["age"] = age_txt(s["age_s"])
            w = st.worker
            ok, why = st.safety.drive_allowed()
            rec = st.recorder
            hist = list(st.state_history)
            snap = {
                "t": now, "clock": time.strftime("%H:%M:%S"),
                "state": state, "reason": reason, "latched": panel.latched,
                "latchReason": panel.latch_reason, "autoReasons": list(st.safety.auto_reasons),
                "perception": st.safety.perception_state or "-",
                "resumeArmed": panel._resume_armed_t is not None,
                "simulated": st.bus.is_simulated(), "demo": self.demo,
                "rows": rows, "sources": sources,
                "worker": {"state": w.state if w else "off", "detail": w.detail if w else "not started",
                           "hello": (w.hello or {}) if w else {}, "restarts": w.restarts if w else 0,
                           "results": w.results if w else 0},
                "perf": {k: (None if v is None else round(v, 2)) for k, v in perf.items()},
                "paintP95": pct(list(items.PAINT_LAT_MS), 95),
                "drive": {"allowed": ok, "text": why, "simHub": st.safety.link_simulated,
                          "last": panel.last.get("result", "")},
                "rec": {"on": rec.recording, "path": str(rec.active) if rec.active else "",
                        "t": (now - rec.meta.get("t_start", now)) if rec.recording else 0.0,
                        "frames": rec.counts["frames"], "dropped": rec.dropped, "stopReason": rec.stop_reason},
                "history": [[t, s] for t, s in hist if now - t <= 60.0],
                "camera": {"connected": st.camera is not None, "address": st.camera.address if st.camera else "",
                           "fps": cam.get("fps"), "kbFrame": cam.get("kb_frame"), "stat": self._cam_stat,
                           "decodeMs": pct(list(st.camera.decode_ms), 50) if st.camera else None},
                "serial": {"connected": st.serial is not None, "label": st.serial.label if st.serial else "",
                           "ok": st.serial.lines_ok if st.serial else 0, "bad": st.serial.lines_bad if st.serial else 0,
                           "tail": (st.serial.raw_tail[-1] if st.serial and st.serial.raw_tail else "")},
                "hub": hub,
                "remember": {"camera": self.last_camera(), "hub": self.last_hub()},
            }
            self._snap = snap
            if state != self._last_state:
                self._last_state = state
                self.stateFlash.emit(state)
                for it in items.feed_items("live"):
                    it.update()
            self.snapChanged.emit()
        except Exception:
            traceback.print_exc()
            app = QGuiApplication.instance()
            app.gp36_exceptions = getattr(app, "gp36_exceptions", 0) + 1

    def _hub_view(self, now):
        """Hub state in words, battery (approx.) and IMU MISSING status for the UI (display only)."""
        st = self.st
        connected = st.hub is not None
        rr = st.bus.read("hub.reasons") if connected else None
        bits = None if rr is None or rr.value is None else int(rr.value)
        vb = st.bus.read("hub.vbat") if connected else None
        bat = battery_view(None if vb is None else vb.value)
        bat.update(stale=bool(vb and vb.stale), age=age_txt(vb.age_s) if vb else "", sim=bool(vb and vb.simulated))
        imu = {}
        watch = getattr(st.hub, "imu_watch", None) if connected else None
        for side, v in (watch.snapshot().items() if watch else ()):
            since = v["since"]
            imu[side] = {"missing": v["missing"], "drops": v["drops"],
                         "since": "" if since is None else time.strftime("%H:%M:%S", time.localtime(st.clock.wall(since))),
                         "for": "" if since is None else age_txt(max(0.0, now - since)),
                         # no IMU sample for > 1 s: say so instead of keeping the last "ok" / "MISSING"
                         "silent": "" if v["last"] is None or now - v["last"] <= 1.0 else age_txt(now - v["last"])}
        return {"connected": connected, "simulated": st.safety.link_simulated, "reasons": bits,
                "stateText": hub_state_text(bits) if connected else "not connected",
                "stale": bool(rr and rr.stale), "battery": bat, "imu": imu}

    @staticmethod
    def _battery_row(b):
        return {"key": "bat", "label": "Battery (approx.)", "value": b["text"] if b["pct"] is None else f"{b['volts']:.1f} V",
                "unit": "" if b["pct"] is None else f"{b['pct']} %", "source": "hub" if b["pct"] is not None else "",
                "age": b["age"], "stale": b["stale"], "missing": b["pct"] is None, "level": b["level"],
                "note": "hub only; - = no hub or switch OFF (< 5.5 V)"}

    @staticmethod
    def _hub_row(h):
        if not h["connected"]:
            return {"key": "hub", "label": "Hub", "value": "-", "unit": "", "source": "", "age": "", "stale": False,
                    "missing": True, "note": "not connected"}
        bits = h["reasons"]
        return {"key": "hub", "label": "Hub: " + (h["stateText"].split(": ", 1)[1] if bits else
                                                   ("no status yet" if bits is None else "no stop reason")),
                "value": "-" if bits is None else ("STOP" if bits else "DRIVE"), "unit": "",
                "source": "hub", "age": "", "stale": h["stale"], "missing": bits is None, "note": "no status yet",
                "detail": h["stateText"]}

    def _speed_row(self):
        r = self._read("serial.enc_l", "hub.enc_l")
        if r is None:
            return {"key": "spd", "label": "Wheel speed", "value": "-", "unit": "counts/s", "source": "", "age": "",
                    "stale": False, "missing": True, "note": "no encoder source"}
        ch = "serial.enc_l" if r.source == "serial" else "hub.enc_l"
        now = self.st.clock.now()
        pts = [p for p in self.st.bus.history(ch, now - 1.0, now) if p[1] is not None]
        rate = None
        if len(pts) >= 2 and pts[-1][0] > pts[0][0]:
            rate = (pts[-1][1] - pts[0][1]) / (pts[-1][0] - pts[0][0])
        dia = self._settings.get("wheel_diameter_mm")
        slots = self._settings.get("encoder_slots") or 20
        if rate is not None and dia:
            return {"key": "spd", "label": "Wheel speed (left)", "value": fmt(rate / slots * math.pi * dia / 1000.0, 2),
                    "unit": "m/s", "source": r.source, "age": age_txt(r.age_s), "stale": r.stale, "missing": False,
                    "note": f"{slots} slots, wheel {dia} mm (settings)"}
        return {"key": "spd", "label": "Wheel rate (left)", "value": fmt(rate, 1), "unit": "counts/s",
                "source": r.source, "age": age_txt(r.age_s), "stale": r.stale, "missing": rate is None,
                "note": "set wheel size in System to get m/s"}

    def _tilt_row(self):
        for side in ("68", "L"):
            ax, ay, az = (self.st.bus.read(f"imu.{side}.{k}") for k in ("ax", "ay", "az"))
            if ax and ay and az and None not in (ax.value, ay.value, az.value):
                pitch, roll = tilt_deg(ax.value, ay.value, az.value)
                return {"key": "tilt", "label": "Tilt pitch / roll", "value": f"{pitch:+.1f} / {roll:+.1f}",
                        "unit": "deg", "source": ax.source, "age": age_txt(ax.age_s), "stale": ax.stale,
                        "missing": False, "note": f"IMU {side}"}
        return {"key": "tilt", "label": "Tilt pitch / roll", "value": "-", "unit": "deg", "source": "", "age": "",
                "stale": False, "missing": True, "note": "no IMU"}

    # ----- frames / results to the picture items (GUI thread) -----
    def _mark(self):
        return "SIMULATED" if self.st.bus.is_simulated() else ""

    def _corridor(self):
        w = self.st.worker
        if w and w.hello:
            return tuple(w.hello.get("fsm", {}).get("corridor_x", (0.25, 0.75)))
        return (0.25, 0.75)

    @Slot(object)
    def _on_frame_gui(self, frame):
        for it in items.feed_items("live"):
            it.push(frame=frame, mark=self._mark(), corridor=self._corridor(), now_fn=self.st.clock.now)

    @Slot(object)
    def _on_result_gui(self, r):
        for it in items.feed_items("live"):
            it.push(result=r)

    # ----- safety actions -----
    @Slot(str)
    def stop(self, source="button"):
        self.st.stop_all(source)
        self._tick()

    @Slot()
    def requestResume(self):
        self.st.safety.request_resume()
        self.st.bus.event("operator", "RESUME requested")
        self._tick()

    @Slot(result=bool)
    def confirmResume(self):
        ok = self.st.safety.confirm_resume()
        self.st.bus.event("operator", "RESUME confirmed" if ok else "RESUME refused")
        if not ok:
            reasons = self.st.safety.auto_reasons
            self.toast.emit("RESUME refused: " + (", ".join(reasons) if reasons else "confirm within 5 s"))
        self._tick()
        return ok

    @Slot()
    def cancelResume(self):
        self.st.safety.cancel_resume()
        self._tick()

    @Slot(int, int, result=str)
    def drive(self, left, right):
        return self.st.safety.drive(left, right)

    # ----- sources -----
    @Slot(str)
    def connectCamera(self, address):
        address = address.strip()
        if not address:
            return
        lst = [a for a in self._settings.get("camera_addresses", DEFAULT_ADDRESSES) if a != address]
        self.setSetting("camera_addresses", [address] + lst[:7])
        self.st.connect_camera(address, simulated=address.startswith("127.0.0.1:") and self.demo)

    @Slot()
    def disconnectCamera(self):
        self.st.disconnect("camera")
        for it in items.feed_items("live"):
            it.clear()

    @Slot(str, int)
    def cameraSet(self, size, q):
        cam = self.st.camera
        if cam is None:
            return
        threading.Thread(target=lambda: self.toast.emit("Camera settings sent" if cam.set_size_quality(size or None, q)
                                                        else "Camera did not answer /set"), daemon=True).start()

    def _poll_cam_stat(self):
        cam = self.st.camera
        if cam is None:
            self._cam_stat = None
            return

        def run():
            s = cam.fetch_stat()
            self._cam_stat = None if s is None else {k: s[k] for k in ("fps", "kb_frame", "size", "q", "rssi")}
        threading.Thread(target=run, daemon=True).start()

    @Slot(result=str)
    def snapshot(self):
        cam = self.st.camera
        f = cam.latest if cam else None
        if f is None:
            self.toast.emit("No picture to save")
            return ""
        d = self.st.data_dir / "snapshots"
        d.mkdir(exist_ok=True)
        tag = "_SIMULATED" if self.st.bus.is_simulated() else ""
        p = d / f"snapshot_{time.strftime('%Y%m%d-%H%M%S')}_{f.w}x{f.h}{tag}.jpg"
        p.write_bytes(f.jpeg)
        self.toast.emit(f"Saved {p.name}")
        return str(p)

    @Slot()
    def refreshPorts(self):
        from ..sources.serial_src import list_ports

        def run():
            self._ports = list_ports()
            self.portsChanged.emit()
        threading.Thread(target=run, daemon=True).start()

    def _get_ports(self):
        return self._ports

    ports = Property("QStringList", _get_ports, notify=portsChanged)

    @Slot(str)
    def connectSerial(self, port):
        """Opens a real COM port: only when Ahmed presses Connect on the bench."""
        from ..sources.serial_src import serial_port_factory
        if not port:
            return
        self.st.connect_serial(serial_port_factory(port), port, simulated=False)

    @Slot()
    def disconnectSerial(self):
        self.st.disconnect("serial")

    @Slot(str)
    def connectHub(self, ip):
        ip = ip.strip()
        if not ip:
            return
        self.setSetting("hub_ip", ip)
        try:
            self.st.connect_hub(ip, simulated=False)
        except OSError as e:
            self.toast.emit(f"Hub link not started: {e}")

    @Slot(result=str)
    def last_camera(self):
        """Last camera address used on the Camera page (not the demo's 127.0.0.1 one), else the bench address."""
        for a in self._settings.get("camera_addresses") or []:
            if a and not a.startswith("127.0.0.1"):
                return a
        return BENCH_CAMERA

    @Slot(result=str)
    def last_hub(self):
        return self._settings.get("hub_ip") or BENCH_HUB

    @Slot()
    def connectAll(self):
        """One button: camera + hub at the remembered addresses (Wi-Fi only; no COM port is opened)."""
        cam, hub = self.last_camera(), self.last_hub()
        self.connectCamera(cam)
        self.connectHub(hub)
        self.toast.emit(f"Connecting camera {cam} and hub {hub}")

    @Slot()
    def disconnectHub(self):
        self.st.disconnect("hub")

    # ----- worker -----
    @Slot()
    def restartWorker(self):
        if self.st.worker is None:
            self.startWorker()
        else:
            self.st.restart_worker()

    @Slot()
    def startWorker(self):
        from ..paths import add_project_to_path  # noqa: F401
        cfg = self._settings.get("config") or "perception/config_card_candidate_laptop.yaml"
        self.st.start_worker(self.st.root / cfg, self._settings.get("device", "auto"))

    @Slot()
    def killWorker(self):
        if self.st.worker:
            self.st.worker.kill()

    # ----- recording -----
    @Slot(str)
    def toggleRecord(self, name=""):
        rec = self.st.recorder
        if rec.recording:
            d = rec.stop("stopped by operator")
            if d is not None:                      # None if the disk-limit stop got there first
                self.toast.emit(f"Recording saved: {d.name}")
            return
        w = self.st.worker
        meta = {"simulated": self.st.bus.is_simulated(), "demo": self.demo, "app": f"{APP_NAME} {__version__}",
                "sources": self.st.bus.snapshot_sources(), "worker": (w.hello if w else None) or {},
                "config": self._settings.get("config") or "perception/config_card_candidate_laptop.yaml",
                "notes": ""}
        try:
            d = rec.start(name or ("demo" if self.demo else "bench"), meta)
            self.toast.emit(f"Recording to {d.name}")
        except Exception as e:
            self.toast.emit(f"Cannot record: {e}")

    # ----- window / items -----
    @Slot(QObject)
    def attachLive(self, item):
        f = self.st.camera.latest if self.st.camera else None
        item.push(frame=f, result=self.st.result, mark=self._mark(), corridor=self._corridor(), now_fn=self.st.clock.now,
                  empty_text="No camera picture. Connect the ESP32-CAM on the Camera page (Ctrl+3), "
                             "or start the program with --demo.")

    @Slot(int, int, int, int, bool)
    def saveWindow(self, x, y, w, h, mx):
        self.setSetting("window", {"x": x, "y": y, "w": w, "h": h, "max": mx})

    # ----- Camera delay wizard -----
    @Slot("QVariantList", result="QVariantMap")
    def delayStats(self, pairs):
        from ..core.benchtests import delay_result
        r = delay_result([(float(a), float(b)) for a, b in (p for p in pairs)])
        return {k: r[k] for k in ("n", "median", "mean", "sd", "min", "max", "iqr")}

    @Slot("QVariantList", result=str)
    def saveDelay(self, pairs):
        from ..core.benchtests import delay_result
        import csv
        r = delay_result([(float(a), float(b)) for a, b in pairs])
        d = self.st.data_dir / "tests"
        d.mkdir(exist_ok=True)
        sim = self.st.bus.is_simulated()
        p = d / f"camera_delay_{time.strftime('%Y%m%d-%H%M%S')}{'_SIMULATED' if sim else ''}.csv"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["# GP36 Station camera end-to-end delay", "SIMULATED camera" if sim else "live camera",
                        f"camera {self.st.camera.address if self.st.camera else '-'}"])
            w.writerow(["# delay = clock on screen - clock seen in the camera picture (both in one photo)"])
            w.writerow(["screen_ms", "picture_ms", "delay_ms"])
            for (a, b), dl in zip(pairs, r["delays"]):
                w.writerow([a, b, f"{dl:.0f}"])
            w.writerow([])
            w.writerow(["n", "median_ms", "mean_ms", "sd_ms", "iqr_ms", "min_ms", "max_ms"])
            w.writerow([r["n"]] + [("" if r[k] is None else f"{r[k]:.1f}") for k in ("median", "mean", "sd", "iqr",
                                                                                     "min", "max")])
        self.toast.emit(f"Saved {p.name}")
        return str(p)

    # ----- Sensors page export -----
    @Slot("QStringList", float, float, result=str)
    def exportSelection(self, channels, t0, t1):
        if t1 < t0:
            t0, t1 = t1, t0
        d = self.st.data_dir / "exports"
        d.mkdir(exist_ok=True)
        tag = "_SIMULATED" if self.st.bus.is_simulated() else ""
        p = d / f"sensors_{time.strftime('%Y%m%d-%H%M%S')}_{t0:.1f}-{t1:.1f}s{tag}.csv"
        import csv
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["# GP36 Station sensor export", "SIMULATED" if tag else "live sources",
                        "t_rx = session clock s (laptop receive time); empty value = missing"])
            w.writerow(["channel", "t_rx", "value"])
            n = 0
            for ch in channels:
                for t, v in self.st.bus.history(ch, t0, t1):
                    w.writerow([ch, f"{t:.4f}", "" if v is None else f"{v:.6g}"])
                    n += 1
        self.toast.emit(f"Exported {n} samples to {p.name}")
        return str(p)

    # ----- misc -----
    @Slot(str)
    def openPath(self, path):
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    @Slot(str)
    def copyText(self, text):
        QGuiApplication.clipboard().setText(text)

    @Slot(result=str)
    def version(self):
        return __version__


class _LiveSource:
    def __init__(self, st):
        self.st = st

    def now(self):
        return self.st.clock.now()

    def history(self, ch, t0, t1):
        return self.st.bus.history(ch, t0, t1)
