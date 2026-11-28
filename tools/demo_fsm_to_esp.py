"""demo_fsm_to_esp.py - GP36 bench demo of the first hardware loop:
camera -> hazard YOLO + COCO YOLO -> PerceptionFSM (unchanged) -> Wi-Fi UDP -> ESP32 -> LED.

ONLY for the ESP32 running hardware/firmware/esp32_link_demo (it never drives motors). Do NOT use it with the
full hub firmware: DRIVE would move the motors there. That is why --demo-sketch must be given.

FSM state -> command: STOP -> STOP; WARNING -> DRIVE 40/40 (ESP LED fast blink); SAFE -> DRIVE 100/100 (slow blink).
Measures, for every FSM state change, the time until the ESP32's status packet shows the new command
("decision-to-ESP acknowledged": heartbeat wait + Wi-Fi to the ESP + ESP status period + Wi-Fi back), plus ping RTT.
Writes a NEW folder runs/demo_esp/<name>_<time>/ (frames.csv, changes.csv, summary.json). Nothing is overwritten.
"""
import argparse, csv, json, sys, threading, time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "hardware" / "laptop"))
from perception.detectors import CombinedDetector          # noqa: E402
from perception.fsm import PerceptionFSM, FsmConfig         # noqa: E402
from perception.latency import summarize                    # noqa: E402
from perception.overlay import draw                         # noqa: E402
from hub_link import HubLink, reason_names                  # noqa: E402

CMD = {"STOP": ("STOP", 0, 0), "WARNING": ("DRIVE", 40, 40), "SAFE": ("DRIVE", 100, 100)}


def esp_matches(status, cmd):
    if status is None:
        return False
    if cmd[0] == "STOP":
        return bool(status["reasons"] & 1)
    return status["reasons"] == 0 and status["mot_l"] == cmd[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--esp-ip", required=True)
    ap.add_argument("--demo-sketch", action="store_true", help="confirm the ESP32 runs esp32_link_demo (no motors)")
    ap.add_argument("--source", default="0")
    ap.add_argument("--config", default=str(ROOT / "perception" / "config_card_candidate_laptop.yaml"))
    ap.add_argument("--device", default="0")
    ap.add_argument("--seconds", type=float, default=90)
    ap.add_argument("--name", default="esp_link")
    ap.add_argument("--no-show", action="store_true")
    a = ap.parse_args()
    if not a.demo_sketch:
        sys.exit("refusing: add --demo-sketch to confirm the ESP32 runs esp32_link_demo (no motors)")

    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    fsm_cfg = FsmConfig.from_dict(cfg["fsm"])
    hz, cc = cfg["hazard"], cfg["coco"]
    det = CombinedDetector({**hz, "weights": str(ROOT / hz["weights"])}, {**cc, "weights": str(ROOT / cc["weights"])}, device=a.device)
    fsm = PerceptionFSM(fsm_cfg)
    det.predict(np.zeros((480, 640, 3), np.uint8))           # warm-up

    out = ROOT / "runs" / "demo_esp" / f"{a.name}_{datetime.now():%Y%m%d-%H%M%S}"
    out.mkdir(parents=True)
    link = HubLink(a.esp_ip, heartbeat_hz=50.0, log_path=str(out / "esp_status.csv"))
    rtts = []
    orig_add = link.sync.add
    def add(*args):
        orig_add(*args); rtts.append(link.sync.samples[-1][0] / 1000.0)
    link.sync.add = add
    link.start()

    pending = {"cmd": None, "t_ns": 0}
    changes, lock, stop_evt = [], threading.Lock(), threading.Event()
    def monitor():                                            # 1 ms polling of the latest ESP status
        while not stop_evt.is_set():
            with lock:
                cmd, t_ns = pending["cmd"], pending["t_ns"]
            if cmd is not None:
                st, rx_ns = link.latest(), link.state.status_rx_ns
                if rx_ns > t_ns and esp_matches(st, cmd):
                    with lock:
                        if pending["cmd"] == cmd and pending["t_ns"] == t_ns:
                            changes.append({"cmd": cmd[0] + str(cmd[1]), "ack_ms": (rx_ns - t_ns) / 1e6})
                            pending["cmd"] = None
            time.sleep(0.001)
    threading.Thread(target=monitor, daemon=True).start()

    cap = cv2.VideoCapture(int(a.source)) if a.source.isdigit() else cv2.VideoCapture(a.source)
    if not cap.isOpened():
        link.close(); sys.exit(f"cannot open source {a.source!r}")
    fcsv = open(out / "frames.csv", "w", newline=""); fw = csv.writer(fcsv)
    fw.writerow(["t_s", "state", "cmd", "esp_reasons", "esp_last_seq", "esp_status_age_ms", "total_ms"])
    t0, last_state, n, lat = time.perf_counter(), None, 0, []
    try:
        while time.perf_counter() - t0 < a.seconds:
            ok, frame = cap.read()
            now = time.perf_counter() - t0
            if not ok:
                if not a.source.isdigit():
                    break                                     # end of a video file
                fsm.tick(now); time.sleep(0.01)
                continue
            ts = time.perf_counter()
            dets, _, _ = det.predict(frame)
            state, reasons = fsm.update(dets, now)
            lat.append((time.perf_counter() - ts) * 1000.0)
            cmd = CMD[state]
            if state != last_state:
                if cmd[0] == "STOP": link.set_stop()
                else: link.set_drive(cmd[1], cmd[2])
                with lock:
                    pending["cmd"], pending["t_ns"] = cmd, time.perf_counter_ns()
                last_state = state
            st, age = link.latest(), link.status_age_s()
            fw.writerow([f"{now:.3f}", state, cmd[0] + str(cmd[1]), st["reasons"] if st else "",
                         st["last_cmd_seq"] if st else "", f"{age * 1000:.0f}" if age is not None else "", f"{lat[-1]:.1f}"])
            n += 1
            if not a.no_show:
                esp_txt = "ESP: no status" if st is None else f"ESP: {'STOP' if st['reasons'] else 'DRIVE'} {reason_names(st['reasons'])}"
                vis = draw(frame, dets, state, reasons, fsm_cfg.corridor_x, esp_txt)
                cv2.imshow("GP36 camera -> FSM -> ESP32", vis)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        stop_evt.set(); link.close(); cap.release(); fcsv.close()
        if not a.no_show:
            cv2.destroyAllWindows()
    with open(out / "changes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["cmd", "ack_ms"]); w.writeheader(); w.writerows(changes)
    summary = {"frames": n, "seconds": round(time.perf_counter() - t0, 1), "esp_ip": a.esp_ip, "config": a.config,
               "detector_plus_fsm_ms": summarize(lat), "decision_to_esp_ack_ms": summarize([c["ack_ms"] for c in changes]),
               "state_changes": len(changes), "ping_rtt_ms": summarize(rtts),
               "esp_status_packets": link.state.packets, "bad_packets": link.state.bad_packets,
               "note": "Laptop + own ESP32 board on Wi-Fi, LED only, no motors. ack = heartbeat wait (<=20 ms at 50 Hz) "
                       "+ Wi-Fi to ESP + ESP status period (<=20 ms) + Wi-Fi back."}
    json.dump(summary, open(out / "summary.json", "w"), indent=2)
    print(json.dumps(summary, indent=2)); print("written to", out)


if __name__ == "__main__":
    main()
