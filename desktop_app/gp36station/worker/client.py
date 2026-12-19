"""Station side of the perception worker: shared memory slots, named pipe, start / watch / restart.

If the worker dies or stops answering, `on_dead(reason)` is called (the station latches STOP) and the UI stays alive.
"""
from __future__ import annotations

import os
import secrets
import subprocess
import sys
import threading
import time
from multiprocessing import shared_memory
from multiprocessing.connection import Client, Listener
from pathlib import Path

MAX_W, MAX_H = 1920, 1080
SLOT_BYTES = MAX_W * MAX_H * 3
N_SLOTS = 2


def worker_script() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent.parent))
    p = base / "gp36station" / "worker" / "perception_worker.py"
    return p if p.is_file() else Path(__file__).resolve().parent / "perception_worker.py"


class WorkerClient:
    def __init__(self, python_exe: Path, root: Path, config: Path, device: str = "auto", clock=time.monotonic,
                 on_result=None, on_dead=None, on_hello=None, answer_timeout_s: float = 3.0,
                 log_path: Path | None = None):
        self.log_path = Path(log_path) if log_path else None
        self.python_exe, self.root, self.config, self.device = Path(python_exe), Path(root), Path(config), device
        self.clock = clock
        self.on_result, self.on_dead, self.on_hello = on_result, on_dead, on_hello
        self.answer_timeout_s = answer_timeout_s
        self.state = "off"            # off, starting, ready, dead
        self.detail = ""
        self.hello: dict | None = None
        self.last_error = ""
        self.proc: subprocess.Popen | None = None
        self._slots: list[shared_memory.SharedMemory] = []
        self._conn = None
        self._listener = None
        self._lock = threading.Lock()
        self._pending = None          # newest frame not yet sent
        self._inflight = None         # (seq, t_sent)
        self._slot_i = 0
        self._last_msg_t = None
        self._gen = 0
        self.restarts = 0
        self.sent = 0
        self.results = 0

    # ----- life cycle -----
    def start(self) -> None:
        self.stop(quiet=True)
        with self._lock:
            self._gen += 1
            gen = self._gen
            self.state, self.detail, self.hello, self.last_error = "starting", "loading models", None, ""
            self._pending, self._inflight = None, None
        if not self.python_exe.is_file():
            self._die(gen, f"main venv python not found: {self.python_exe}")
            return
        if not self._slots:
            tag = f"gp36st_{os.getpid()}_{secrets.token_hex(3)}"
            self._slots = [shared_memory.SharedMemory(name=f"{tag}_{i}", create=True, size=SLOT_BYTES)
                           for i in range(N_SLOTS)]
        address = rf"\\.\pipe\gp36station-{os.getpid()}-{gen}-{secrets.token_hex(4)}"
        key = secrets.token_bytes(16)
        self._listener = Listener(address, family="AF_PIPE", authkey=key)
        cmd = [str(self.python_exe), str(worker_script()), "--address", address, "--authkey", key.hex(),
               "--shm", ",".join(s.name for s in self._slots), "--root", str(self.root), "--config", str(self.config),
               "--device", self.device]
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        err = open(self.log_path, "ab") if self.log_path else subprocess.DEVNULL   # a file never blocks the worker
        self.proc = subprocess.Popen(cmd, cwd=str(self.root), creationflags=flags, stdin=subprocess.DEVNULL,
                                     stdout=err, stderr=err)
        if err is not subprocess.DEVNULL:
            err.close()
        self._last_msg_t = self.clock()
        threading.Thread(target=self._accept, args=(gen, self._listener, address, key), daemon=True).start()

    def _accept(self, gen, listener, address, key) -> None:
        box = {}

        def acc():
            try:
                box["c"] = listener.accept()
            except Exception as e:
                box["e"] = e
        t = threading.Thread(target=acc, daemon=True)
        t.start()
        end = time.monotonic() + 30.0
        while t.is_alive() and time.monotonic() < end:
            if self.proc is None or self.proc.poll() is not None:
                break
            t.join(0.1)
        if "c" not in box:
            if t.is_alive():                          # unblock accept() with a dummy client
                try:
                    Client(address, family="AF_PIPE", authkey=key).close()
                except Exception:
                    pass
            self._die(gen, "worker did not connect" + self._stderr_tail())
            return
        conn = box["c"]
        with self._lock:
            if gen != self._gen:
                conn.close()
                return
            self._conn = conn
        self._rx(gen, conn)

    def _rx(self, gen, conn) -> None:
        while True:
            try:
                msg = conn.recv()
            except (EOFError, OSError):               # EOF, broken pipe: the worker is gone
                self._die(gen, "worker exited" + self._stderr_tail())
                return
            except Exception as e:                    # a message that cannot be read: treat as a dead worker
                self._die(gen, f"bad message from worker: {type(e).__name__}: {e}"[:200])
                return
            with self._lock:
                if gen != self._gen:
                    return
                self._last_msg_t = self.clock()
            kind = msg[0]
            if kind == "hello":
                with self._lock:
                    self.hello, self.state, self.detail = msg[1], "ready", msg[1].get("device", "")
                if self.on_hello:
                    self.on_hello(msg[1])
                self._send_pending()
            elif kind == "result":
                with self._lock:
                    self._inflight = None
                    self.results += 1
                if self.on_result:
                    self.on_result(msg[1])
                self._send_pending()
            elif kind == "error":
                self.last_error = msg[1]
                self._die(gen, "worker error: " + msg[1].strip().splitlines()[-1][:200])
                return

    def _stderr_tail(self) -> str:
        if self.log_path is None or not self.log_path.is_file():
            return ""
        try:
            with open(self.log_path, "rb") as f:
                f.seek(max(0, f.seek(0, 2) - 1500))
                tail = f.read().decode(errors="replace").strip()
        except OSError:
            return ""
        lines = [x for x in tail.splitlines() if "Error" in x or "Exception" in x or "Traceback" in x]
        if lines:
            self.last_error = tail
            return ": " + lines[-1][:160]
        return ""

    def _die(self, gen, reason: str) -> None:
        with self._lock:
            if gen != self._gen or self.state == "dead":
                return
            self.state, self.detail = "dead", reason
            self._inflight = None
        if self.on_dead:
            self.on_dead(reason)

    def check(self) -> None:
        """Call a few times per second: detects a dead process or a worker that stopped answering."""
        with self._lock:
            gen, state, inflight, last = self._gen, self.state, self._inflight, self._last_msg_t
        if state in ("off", "dead"):
            return
        if self.proc is not None and self.proc.poll() is not None:
            self._die(gen, f"worker process ended (code {self.proc.returncode})" + self._stderr_tail())
        elif state == "starting":
            if last is not None and self.clock() - last > 120.0:     # import torch + loading can hold the GIL
                self._die(gen, "worker did not finish loading in 120 s")
        elif last is not None and self.clock() - last > self.answer_timeout_s:
            self._die(gen, "worker not answering")
        elif inflight is not None and self.clock() - inflight[1] > max(self.answer_timeout_s, 10.0):
            self._die(gen, "detection took too long")

    def restart(self) -> None:
        self.restarts += 1
        self.start()

    def kill(self) -> None:
        """For tests and the self test: kill the process the hard way."""
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()

    def stop(self, quiet: bool = False) -> None:
        with self._lock:
            self._gen += 1
            conn, self._conn = self._conn, None
            self.state = "off"
        if conn is not None:
            try:
                conn.send(("quit",))
            except Exception:
                pass
            try:
                conn.close()
            except Exception:
                pass
        if self.proc is not None:
            try:
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            self.proc = None
        if self._listener is not None:
            try:
                self._listener.close()
            except Exception:
                pass
            self._listener = None

    def close(self) -> None:
        self.stop()
        for s in self._slots:
            try:
                s.close()
                s.unlink()
            except Exception:
                pass
        self._slots = []

    # ----- frames -----
    def submit(self, seq: int, bgr, t_rx: float) -> None:
        """Offer the newest frame. Older pending frames are dropped (latest-frame policy)."""
        with self._lock:
            self._pending = (seq, bgr, t_rx)
        self._send_pending()

    def _send_pending(self) -> None:
        with self._lock:
            if self.state != "ready" or self._inflight is not None or self._pending is None or self._conn is None:
                return
            seq, bgr, t_rx = self._pending
            self._pending = None
            h, w = bgr.shape[:2]
            if w > MAX_W or h > MAX_H:
                return
            slot = self._slot_i
            self._slot_i = (self._slot_i + 1) % N_SLOTS
            n = h * w * 3
            self._slots[slot].buf[:n] = bgr.reshape(-1).data if bgr.flags.c_contiguous else bgr.copy().reshape(-1).data
            self._inflight = (seq, self.clock())
            conn = self._conn
            try:
                conn.send(("frame", slot, seq, w, h, t_rx))
                self.sent += 1
            except OSError:
                self._inflight = None
