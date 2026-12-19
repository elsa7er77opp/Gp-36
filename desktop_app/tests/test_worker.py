"""Phase 3: the worker (shared memory + pipe) gives the same detections as CombinedDetector.predict called directly
on the same frames, and a killed worker can be restarted. Runs the real models (CPU in Claude Code's sandbox)."""
import json
import subprocess
import time

import numpy as np
import pytest

from gp36station.sources.fake_camera import Scene
from gp36station.sources.demo import obstacle_picture
from gp36station.worker.client import WorkerClient

CFG = "perception/config_card_candidate_laptop.yaml"


def frames(root, n=6):
    sc = Scene(obstacle_picture(root))
    out = []
    for i in range(n):
        sc.t0 = time.perf_counter() - (7.0 + i * 1.6)       # walk through the approach of the obstacle
        out.append(sc.render(640, 480))
    return out


def run_worker(w, imgs, timeout=60):
    res = []
    w.on_result = res.append
    for i, img in enumerate(imgs):
        w.submit(i, img, float(i))
        end = time.monotonic() + timeout
        while len(res) <= i and time.monotonic() < end:
            w.check()
            time.sleep(0.02)
    return res


def wait_ready(w, timeout=180):
    end = time.monotonic() + timeout
    while w.state == "starting" and time.monotonic() < end:
        w.check()
        time.sleep(0.1)
    return w.state == "ready"


@pytest.mark.slow
def test_worker_matches_direct_predict(root, tmp_path):
    imgs = frames(root)
    for i, im in enumerate(imgs):
        np.save(tmp_path / f"f{i:02d}.npy", im)
    w = WorkerClient(root / "venv/Scripts/python.exe", root, root / CFG, log_path=tmp_path / "w.log")
    w.start()
    try:
        assert wait_ready(w), w.detail
        res = run_worker(w, imgs)
    finally:
        w.close()
    assert len(res) == len(imgs)
    direct = json.loads(subprocess.check_output(
        [str(root / "venv/Scripts/python.exe"), str(__import__("pathlib").Path(__file__).with_name("direct_predict.py")),
         str(root), str(root / CFG), str(tmp_path)], cwd=str(root), stderr=subprocess.DEVNULL, text=True).strip().splitlines()[-1])
    n_det = 0
    for r, d in zip(res, direct):
        a = sorted((x[0], x[1], round(x[3], 4), *[round(v, 2) for v in x[4:8]]) for x in r["dets"])
        b = sorted((x[0], x[1], round(x[3], 4), *[round(v, 2) for v in x[4:8]]) for x in d)
        assert a == b
        n_det += len(a)
    assert n_det > 0, "no detections at all - the comparison would be empty"
    ev = __import__("pathlib").Path(__file__).resolve().parents[1] / "evidence"
    ev.mkdir(exist_ok=True)
    (ev / "phase3_worker_match.txt").write_text(
        f"test_worker_matches_direct_predict {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"frames {len(res)}, detections compared {n_det}, all equal (label, class, conf 4 dp, box 2 dp)\n"
        f"device: {w.hello.get('device') if w.hello else '?'} (SIMULATED drawn frames from the fake camera scene)\n",
        encoding="utf-8")


@pytest.mark.slow
def test_killed_worker_is_detected_and_restarted(root, tmp_path):
    dead = []
    w = WorkerClient(root / "venv/Scripts/python.exe", root, root / CFG, on_dead=dead.append,
                     log_path=tmp_path / "w.log")
    w.start()
    try:
        assert wait_ready(w)
        w.kill()
        end = time.monotonic() + 5
        while not dead and time.monotonic() < end:
            w.check()
            time.sleep(0.05)
        assert dead and w.state == "dead"
        w.restart()
        assert wait_ready(w) and w.restarts == 1
        assert len(run_worker(w, frames(root, 2))) == 2
    finally:
        w.close()
