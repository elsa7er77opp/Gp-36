"""GP36 Station perception worker. Runs in the MAIN project venv (venv\\Scripts\\python.exe: torch, CUDA, Ultralytics).

It reuses the project code unchanged: perception.detectors.CombinedDetector -> perception.tracking (make_tracker) ->
perception.fsm.PerceptionFSM. Frames arrive through shared memory (BGR uint8), commands and results through a
local named pipe (multiprocessing.connection). Only one frame is in flight; the station always sends the newest.

This file must stay self-contained (no gp36station imports): the main venv has no PySide6.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
import threading
import time
import traceback
from multiprocessing import shared_memory
from multiprocessing.connection import Client
from pathlib import Path


def sha16(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def plain(d):
    """Only built-in types cross the pipe (the station side has no torch: a TorchVersion would not unpickle)."""
    import json
    return json.loads(json.dumps(d, default=str))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", required=True)
    ap.add_argument("--authkey", required=True)
    ap.add_argument("--shm", required=True, help="comma-separated shared memory names, one per slot")
    ap.add_argument("--root", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--device", default="auto")
    a = ap.parse_args(argv)

    conn = Client(a.address, family="AF_PIPE", authkey=bytes.fromhex(a.authkey))
    send_lock = threading.Lock()

    def send(msg):
        with send_lock:
            conn.send(msg)

    stop = threading.Event()

    def beat():
        while not stop.wait(0.5):
            try:
                send(("beat", time.time()))
            except OSError:
                os._exit(3)                 # station gone: exit quietly

    threading.Thread(target=beat, daemon=True).start()

    try:
        root = Path(a.root)
        sys.path.insert(0, str(root))
        os.chdir(root)
        import numpy as np
        import yaml
        import torch
        from perception.detectors import CombinedDetector
        from perception.fsm import FsmConfig, PerceptionFSM
        from perception.tracking import make_tracker

        cfg_path = Path(a.config)
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        hz, cc = cfg["hazard"], cfg["coco"]
        hz_w, cc_w = root / hz["weights"], root / cc["weights"]
        device = None if a.device == "auto" else a.device
        t0 = time.perf_counter()
        det = CombinedDetector({**hz, "weights": hz_w}, {**cc, "weights": cc_w}, device=device)
        fsm = PerceptionFSM(FsmConfig.from_dict(cfg["fsm"]))
        tracker = make_tracker(cfg.get("tracker"))
        warm = np.zeros((480, 640, 3), np.uint8)
        _, wh, wc = det.predict(warm)
        cuda = bool(torch.cuda.is_available())
        dev_name = torch.cuda.get_device_name(0) if cuda and device != "cpu" else "cpu"
        send(("hello", plain({
            "pid": os.getpid(), "python": sys.version.split()[0], "torch": torch.__version__, "cuda": cuda,
            "device": dev_name, "config": str(cfg_path), "load_ms": round((time.perf_counter() - t0) * 1000, 1),
            "warm_hazard_ms": round(wh, 1), "warm_coco_ms": round(wc, 1),
            "weights": {"hazard": [hz["weights"], sha16(hz_w)], "coco": [cc["weights"], sha16(cc_w)]},
            "fsm": cfg["fsm"],
        })))
    except Exception:
        send(("error", traceback.format_exc()[-2000:]))
        stop.set()
        return 2

    slots = [shared_memory.SharedMemory(name=n) for n in a.shm.split(",")]
    t_start = time.perf_counter()
    try:
        while True:
            msg = conn.recv()
            while conn.poll(0):                  # keep only the newest message
                nxt = conn.recv()
                if nxt[0] == "quit":
                    return 0
                if nxt[0] == "frame" and msg[0] == "frame":
                    send(("skipped", msg[2]))
                msg = nxt
            if msg[0] == "quit":
                return 0
            if msg[0] == "reset":
                fsm = PerceptionFSM(FsmConfig.from_dict(cfg["fsm"]))
                tracker.reset()
                continue
            if msg[0] != "frame":
                continue
            _, slot, seq, w, h, t_rx = msg
            t_got = time.perf_counter()
            frame = np.ndarray((h, w, 3), np.uint8, buffer=slots[slot].buf).copy()
            send(("taken", seq))                   # the slot may be reused from now on
            dets, h_ms, c_ms = det.predict(frame)
            t1 = time.perf_counter()
            dets = tracker.update(dets, t_rx)
            t2 = time.perf_counter()
            state, reasons = fsm.update(dets, t_rx)
            t3 = time.perf_counter()
            send(("result", {
                "seq": seq, "t_rx": t_rx, "wh": [w, h],
                "dets": [(d.ns, d.cls_id, d.name, float(d.conf), *[float(v) for v in d.xyxy], d.track_id)
                         for d in dets],
                "hazard_ms": h_ms, "coco_ms": c_ms, "track_ms": (t2 - t1) * 1000, "fsm_ms": (t3 - t2) * 1000,
                "worker_ms": (t3 - t_got) * 1000, "state": state, "reasons": list(reasons),
                "uptime_s": time.perf_counter() - t_start,
            }))
    except (EOFError, OSError):
        return 0
    except Exception:
        try:
            send(("error", traceback.format_exc()[-2000:]))
        except OSError:
            pass
        return 2
    finally:
        stop.set()
        for s in slots:
            s.close()


if __name__ == "__main__":
    sys.exit(main())
