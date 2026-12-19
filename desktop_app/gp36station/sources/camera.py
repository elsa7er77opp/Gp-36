"""ESP32-CAM (test05_esp32cam_tune) MJPEG client. One thread opens the stream ONCE and shares every frame with all
subscribers (the ESP32-CAM serves one stream viewer at a time).

Endpoints (test05 sketch): http://<ip>:81/stream (MJPEG), http://<ip>/jpg, http://<ip>/stat, http://<ip>/set?size=..&q=..
"""
from __future__ import annotations

import http.client
import threading
import time
import urllib.parse
import urllib.request
from collections import deque
from dataclasses import dataclass

import numpy as np

from ..core.bus import Bus, SourceInfo
from ..core.parsers import parse_cam_stat


@dataclass
class Frame:
    seq: int
    jpeg: bytes
    t_rx: float               # session clock when the last byte arrived
    t_decoded: float
    w: int = 0
    h: int = 0
    bgr: np.ndarray | None = None


def decode_jpeg(data: bytes) -> np.ndarray | None:
    import cv2
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return img


def split_host(address: str) -> tuple[str, int, int]:
    """'192.168.4.1' -> (host, http port 80, stream port 81); 'host:8090' -> stream on 8090, control on 8090."""
    a = address.strip().replace("http://", "").rstrip("/")
    a = a.split("/")[0]
    if ":" in a:
        host, port = a.rsplit(":", 1)
        p = int(port)
        return host, p, p
    return a, 80, 81


class MjpegCamera:
    def __init__(self, bus: Bus, address: str, name: str = "camera", simulated: bool = False, timeout_s: float = 3.0):
        self.bus = bus
        self.address = address
        self.host, self.ctl_port, self.stream_port = split_host(address)
        self.name = name
        self.info = bus.register(SourceInfo(name, "camera", simulated=simulated, stale_after_s=1.0))
        self.timeout_s = timeout_s
        self.subscribers: list = []           # callables(Frame), called in the camera thread
        self.latest: Frame | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._seq = 0
        self._times = deque(maxlen=120)        # (t_rx, nbytes)
        self.last_stat: dict | None = None
        self.decode_ms = deque(maxlen=120)

    # ----- control -----
    def start(self) -> "MjpegCamera":
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name=f"{self.name}-mjpeg", daemon=True)
        self._thread.start()
        return self

    def close(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)
        self.bus.set_state(self.name, "off", "closed")

    def stats(self) -> dict:
        """Measured on this laptop from receive times of the last ~2 s."""
        now = self.bus.clock.now()
        pts = [p for p in list(self._times) if now - p[0] <= 2.0]
        if len(pts) < 2:
            return {"fps": None, "kb_frame": None, "kbs": None}
        span = pts[-1][0] - pts[0][0]
        fps = (len(pts) - 1) / span if span > 0 else None
        kb = sum(p[1] for p in pts) / len(pts) / 1024.0
        return {"fps": fps, "kb_frame": kb, "kbs": None if fps is None else fps * kb}

    def _ctl_get(self, path: str, timeout: float = 2.0) -> bytes:
        url = f"http://{self.host}:{self.ctl_port}{path}"
        with urllib.request.urlopen(url, timeout=timeout) as r:     # noqa: S310 (local camera address)
            return r.read()

    def set_size_quality(self, size: str | None = None, q: int | None = None) -> bool:
        qs = {}
        if size:
            qs["size"] = size
        if q is not None:
            qs["q"] = str(int(max(8, min(40, q))))
        try:
            self._ctl_get("/set?" + urllib.parse.urlencode(qs))
            self.bus.event(self.name, f"set {qs}")
            return True
        except OSError as e:
            self.bus.event(self.name, f"set failed: {e}")
            return False

    def fetch_stat(self) -> dict | None:
        try:
            self.last_stat = parse_cam_stat(self._ctl_get("/stat").decode(errors="replace"))
        except OSError:
            self.last_stat = None
        return self.last_stat

    # ----- stream thread -----
    def _run(self) -> None:
        backoff = 0.5
        while not self._stop.is_set():
            self.bus.set_state(self.name, "connecting", f"{self.host}:{self.stream_port}")
            try:
                self._stream_once()
                backoff = 0.5
            except (OSError, http.client.HTTPException, ValueError) as e:
                if self._stop.is_set():
                    break
                self.bus.set_state(self.name, "fault", f"{type(e).__name__}: {e}"[:120])
            if self._stop.wait(backoff):
                break
            backoff = min(3.0, backoff * 2)

    def _stream_once(self) -> None:
        conn = http.client.HTTPConnection(self.host, self.stream_port, timeout=self.timeout_s)
        try:
            conn.request("GET", "/stream")
            resp = conn.getresponse()
            if resp.status != 200:
                raise OSError(f"HTTP {resp.status}")
            ctype = resp.getheader("Content-Type", "")
            boundary = None
            if "boundary=" in ctype:
                boundary = ctype.split("boundary=", 1)[1].strip().strip('"')
            self.bus.set_state(self.name, "live", f"{self.host}:{self.stream_port}")
            while not self._stop.is_set():
                data = self._read_part(resp, boundary)
                if data is None:
                    raise OSError("stream ended")
                t_rx = self.bus.clock.now()
                self._deliver(data, t_rx)
        finally:
            conn.close()

    @staticmethod
    def _read_part(resp, boundary: str | None) -> bytes | None:
        """Read one part: skip to headers, use Content-Length; without it, scan for JPEG start/end markers."""
        length = None
        while True:
            line = resp.readline(1024)        # resp (not resp.fp): decodes HTTP chunked transfer (ESP32 httpd)
            if not line:
                return None
            s = line.strip()
            if not s:
                if length is not None:
                    break
                continue
            if s.lower().startswith(b"content-length:"):
                length = int(s.split(b":", 1)[1])
            if s.startswith(b"\xff\xd8"):            # no headers: raw JPEG start
                rest = MjpegCamera._read_until_eoi(resp)
                return line.lstrip() + rest if rest is not None else None
        data = resp.read(length)
        if len(data) != length:
            return None
        return data

    @staticmethod
    def _read_until_eoi(resp) -> bytes | None:
        buf = bytearray()
        while True:
            chunk = resp.read(1)
            if not chunk:
                return None
            buf += chunk
            if buf[-2:] == b"\xff\xd9":
                return bytes(buf)

    def _deliver(self, data: bytes, t_rx: float) -> None:
        t0 = time.perf_counter()
        img = decode_jpeg(data)
        self.decode_ms.append((time.perf_counter() - t0) * 1000.0)
        if img is None:
            self.bus.event(self.name, "bad JPEG frame skipped")
            return
        self._seq += 1
        f = Frame(self._seq, data, t_rx, self.bus.clock.now(), img.shape[1], img.shape[0], img)
        self._times.append((t_rx, len(data)))
        self.latest = f
        self.bus.touch(self.name, t_rx)
        if self.info.state != "live":
            self.bus.set_state(self.name, "live", f"{self.host}:{self.stream_port}")
        for fn in list(self.subscribers):
            try:
                fn(f)
            except Exception as e:  # a bad subscriber must not kill the camera
                self.bus.event(self.name, f"subscriber error: {e}")
