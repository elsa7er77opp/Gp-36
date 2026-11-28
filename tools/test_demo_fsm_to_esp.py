"""Loopback test for demo_fsm_to_esp.py without hardware or YOLO.
A Python emulator of hardware/firmware/esp32_link_demo listens on 127.0.0.1:5005 and answers like the sketch
(Q replies, 50 Hz S status with reasons/mot_l). Detector, camera and FSM are scripted stubs; the real HubLink,
command mapping, ack timing and output files are exercised. Run: python tools/test_demo_fsm_to_esp.py"""
import json, socket, sys, threading, time, types
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
stub = types.ModuleType("perception.detectors")
class FakeDet:
    def __init__(self, *a, **k): pass
    def predict(self, frame): time.sleep(0.03); return [], 0.0, 0.0
stub.CombinedDetector = FakeDet
sys.modules["perception.detectors"] = stub
import cv2
class FakeCap:
    def __init__(self, *_): pass
    def isOpened(self): return True
    def read(self): return True, np.zeros((480, 640, 3), np.uint8)
    def release(self): pass
cv2.VideoCapture = FakeCap
import demo_fsm_to_esp as demo
SEQ = ["SAFE", "WARNING", "STOP", "SAFE", "STOP", "WARNING"]
class ScriptFSM:
    def __init__(self, cfg): self.t0 = None
    def update(self, dets, t):
        self.t0 = t if self.t0 is None else self.t0
        return SEQ[min(int((t - self.t0) / 0.6), len(SEQ) - 1)], []
    def tick(self, t): return "STOP", []
demo.PerceptionFSM = ScriptFSM

stop = threading.Event()
def fake_esp():                                  # mirrors esp32_link_demo.ino logic
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(("127.0.0.1", 5005)); rx.settimeout(0.002)
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    have, last, drive, l, r, seq, lseq, nxt = False, 0.0, False, 0, 0, 0, 0, 0.0
    while not stop.is_set():
        try:
            data, _ = rx.recvfrom(256); p = data.decode().strip().split(",")
            if p[0] == "C": have, last, drive, l, r, lseq = True, time.monotonic(), p[3] == "DRIVE", int(p[4]), int(p[5]), int(p[1])
            elif p[0] == "P":
                us = int(time.monotonic() * 1e6) & 0xFFFFFFFF
                tx.sendto(f"Q,{p[1]},{p[2]},{us},{us}".encode(), ("127.0.0.1", 5006))
        except socket.timeout:
            pass
        now = time.monotonic()
        if now >= nxt:
            nxt = now + 0.02; seq += 1
            why = 16 if not have else (2 if now - last > 0.3 else (0 if drive else 1))
            ml, mr = (0, 0) if why else (l, r)
            tx.sendto((f"S,{seq},{int(now*1e6)&0xFFFFFFFF},{why},{ml},{mr},-1,0,-1,-1,-1,0,0,0,0,0,"
                       f"{int((now-last)*1000) if have else -1},{lseq},0,-50").encode(), ("127.0.0.1", 5006))
threading.Thread(target=fake_esp, daemon=True).start(); time.sleep(0.2)
sys.argv = ["demo", "--esp-ip", "127.0.0.1", "--demo-sketch", "--no-show", "--seconds", "4", "--name", "loopback_test",
            "--device", "cpu"]
demo.main(); stop.set()
out = sorted((ROOT / "runs" / "demo_esp").glob("loopback_test_*"))[-1]
s = json.load(open(out / "summary.json"))
assert s["state_changes"] == len(SEQ), s
assert s["decision_to_esp_ack_ms"]["p95"] < 100, s
assert s["ping_rtt_ms"]["n"] > 0 and s["bad_packets"] == 0, s
print("LOOPBACK OK", out)
