"""SIMULATED camera for --demo and tests: an MJPEG server that copies the test05_esp32cam_tune endpoints
(/stream on its port, /jpg, /stat, /set?size=..&q=..) and serves a drawn road scene.

It runs as its OWN process (python -m gp36station.sources.fake_camera, or the exe with --fake-camera), so the
station program itself contains no web server. Every frame carries the word SIMULATED and a millisecond clock.

Optional obstacle: if the main venv's Ultralytics sample picture (ultralytics/assets/bus.jpg - a package demo
picture, not a project train/val/test image) is found, a crop of it approaches in the corridor every 20 s so the
real models have something to detect. Without it, a drawn box approaches instead.
"""
from __future__ import annotations

import argparse
import math
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np

SIZES = {"qvga": (320, 240), "cif": (400, 296), "hvga": (480, 320), "vga": (640, 480)}
CYCLE_S = 20.0


class Scene:
    def __init__(self, obstacle_path: str | None = None):
        self.obstacle = None
        if obstacle_path and Path(obstacle_path).is_file():
            img = cv2.imread(obstacle_path)
            if img is not None:
                # bus.jpg is 810x1080; the lower-left person + bus front make a clear "obstacle ahead"
                h, w = img.shape[:2]
                self.obstacle = img[int(h * 0.25):int(h * 0.95), 0:int(w * 0.75)].copy()
        self.t0 = time.perf_counter()

    def render(self, w: int, h: int) -> np.ndarray:
        t = time.perf_counter() - self.t0
        img = np.zeros((h, w, 3), np.uint8)
        hor = int(h * 0.42)
        # sky and ground
        sky = np.linspace(200, 150, hor, dtype=np.float32)[:, None]
        img[:hor] = np.stack([sky + 20, sky + 5, sky - 15], -1).astype(np.uint8)
        img[hor:] = (70, 92, 84)
        # road trapezoid
        road = np.array([[int(w * 0.46), hor], [int(w * 0.54), hor], [int(w * 0.98), h], [int(w * 0.02), h]], np.int32)
        cv2.fillPoly(img, [road], (88, 88, 92))
        # moving dashed centre line
        for k in range(12):
            z = ((k / 12.0) + t * 0.35) % 1.0
            y1 = hor + (h - hor) * z ** 2
            y2 = hor + (h - hor) * min(1.0, (z + 0.035)) ** 2
            half = 1 + 6 * z
            cv2.fillPoly(img, [np.array([[w / 2 - half, y1], [w / 2 + half, y1], [w / 2 + half * 1.2, y2],
                                         [w / 2 - half * 1.2, y2]], np.int32)], (225, 225, 225))
        # pothole every cycle (drawn, may or may not be detected by the hazard model)
        zp = ((t + 6.0) % CYCLE_S) / CYCLE_S
        if zp < 0.5:
            z = zp * 2
            cy = int(hor + (h - hor) * z ** 2)
            cv2.ellipse(img, (int(w * 0.44), cy), (int(4 + 60 * z), int(2 + 18 * z)), 0, 0, 360, (40, 42, 46), -1)
        # approaching obstacle
        phase = (t % CYCLE_S) / CYCLE_S
        if 0.35 < phase < 0.85:
            z = (phase - 0.35) / 0.5
            ow = int(w * (0.08 + 0.55 * z))
            cx, base = int(w * 0.52), int(hor + (h - hor) * (0.15 + 0.85 * z))
            if self.obstacle is not None:
                oh = int(ow * self.obstacle.shape[0] / self.obstacle.shape[1])
                patch = cv2.resize(self.obstacle, (ow, max(1, oh)))
                y1, x1 = max(0, base - oh), max(0, cx - ow // 2)
                ph, pw = min(oh, h - y1), min(ow, w - x1)
                img[y1:y1 + ph, x1:x1 + pw] = patch[oh - ph:oh, :pw] if base - oh < 0 else patch[:ph, :pw]
            else:
                cv2.rectangle(img, (cx - ow // 2, base - int(ow * 1.4)), (cx + ow // 2, base), (40, 60, 170), -1)
        # honesty marks + clock (for the delay wizard demo)
        cv2.rectangle(img, (0, 0), (int(118 * w / 640), int(22 * h / 480)), (20, 20, 20), -1)
        cv2.putText(img, "SIMULATED", (4, int(16 * h / 480)), cv2.FONT_HERSHEY_SIMPLEX, 0.5 * w / 640, (255, 255, 255),
                    1, cv2.LINE_AA)
        ms = int((time.time() % 1000) * 1000)
        cv2.putText(img, f"{ms:07d} ms", (w - int(150 * w / 640), int(16 * h / 480)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5 * w / 640, (255, 255, 255), 1, cv2.LINE_AA)
        return img


class CamState:
    def __init__(self, fps: float, obstacle: str | None):
        self.size, self.q, self.fps = "vga", 12, fps
        self.scene = Scene(obstacle)
        self.lock = threading.Lock()
        self.frames = []          # (t, nbytes) for /stat
        self.latest = None
        self.stop = threading.Event()
        self.viewers = 0

    def produce(self):
        period = 1.0 / self.fps
        nxt = time.perf_counter()
        while not self.stop.is_set():
            with self.lock:
                w, h = SIZES[self.size]
                q = self.q
            img = self.scene.render(w, h)
            # ESP32 q 8 (best)..40 (smallest) -> OpenCV quality 95..30
            quality = int(95 - (q - 8) * (65 / 32))
            ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
            if ok:
                data = buf.tobytes()
                with self.lock:
                    self.latest = data
                    now = time.perf_counter()
                    self.frames = [f for f in self.frames if now - f[0] < 2.0] + [(now, len(data))]
            nxt += period
            time.sleep(max(0.0, nxt - time.perf_counter()))

    def stat(self) -> str:
        with self.lock:
            fr = list(self.frames)
            size, q = self.size, self.q
        fps = (len(fr) - 1) / (fr[-1][0] - fr[0][0]) if len(fr) > 1 and fr[-1][0] > fr[0][0] else 0.0
        kb = sum(f[1] for f in fr) / max(1, len(fr)) / 1024.0
        return f"{fps:.1f} fps | {fps * kb:.0f} kB/s | {kb:.1f} kB per frame | {size} q{q} | -40 dBm"


def make_handler(st: CamState):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/stream":
                return self._stream()
            if u.path == "/jpg":
                with st.lock:
                    data = st.latest or b""
                return self._send(200, "image/jpeg", data)
            if u.path == "/stat":
                return self._send(200, "text/plain", st.stat().encode())
            if u.path == "/set":
                qs = parse_qs(u.query)
                with st.lock:
                    if "size" in qs and qs["size"][0] in SIZES:
                        st.size = qs["size"][0]
                    if "q" in qs:
                        try:
                            st.q = max(8, min(40, int(qs["q"][0])))
                        except ValueError:
                            pass
                return self._send(200, "text/plain", b"OK")
            return self._send(404, "text/plain", b"not found")

        def _send(self, code, ctype, data):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace;boundary=gp36frame")
            self.end_headers()
            last = None
            try:
                while not st.stop.is_set():
                    with st.lock:
                        data = st.latest
                    if data is None or data is last:
                        time.sleep(0.003)
                        continue
                    last = data
                    self.wfile.write(b"\r\n--gp36frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                     + str(len(data)).encode() + b"\r\n\r\n" + data)
                    self.wfile.flush()
            except (ConnectionError, OSError):
                pass
    return H


def serve(port: int, fps: float = 15.0, obstacle: str | None = None, host: str = "127.0.0.1"):
    st = CamState(fps, obstacle)
    threading.Thread(target=st.produce, daemon=True).start()
    srv = ThreadingHTTPServer((host, port), make_handler(st))
    srv.daemon_threads = True
    return srv, st


def main(argv=None):
    ap = argparse.ArgumentParser(description="SIMULATED ESP32-CAM (test05 endpoints) for GP36 Station --demo")
    ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--fps", type=float, default=15.0)
    ap.add_argument("--obstacle", default=None)
    a = ap.parse_args(argv)
    srv, st = serve(a.port, a.fps, a.obstacle)
    print(f"SIMULATED camera on http://127.0.0.1:{a.port}/stream", flush=True)
    try:
        srv.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        st.stop.set()
        srv.server_close()


if __name__ == "__main__":
    main()
