"""IMU surface classification on PUBLIC data (PVS) - A6 pipeline study. NOT A6 EVIDENCE (A6 needs our own recordings).

Owner approval 2026-11-26 (review/plan_W10/PROMPT_IMU_PUBLIC_DATA.md): PVS download, separate venv with scikit-learn,
CPU classifiers. Run with the separate venv:
    %USERPROFILE%\\.venvs\\gp36_imu\\Scripts\\python.exe tools\\imu_public_eval.py
Loader and split functions need numpy only (tested by tests/test_imu_public_eval.py with the main venv).

Design (rules from the prompt):
- Per-sample labels from dataset_labels.csv (one row per IMU sample); window labels from the fraction of event samples
  inside the window, never from the recording.
- Version A (labels that really exist): bump vs no_bump (speed_bump_asphalt / speed_bump_cobblestone vs no_speed_bump).
- Version B (ASSUMPTION, reported separately): bump / pothole_proxy / smooth, where pothole_proxy = "bad_road" on the
  left or right side with no bump (PVS has NO pothole label) and smooth = good_road on both sides, no bump.
- Channels like our hub (perception/imu_surface.CHANNELS = azL, azR, gxL, gxR, gyL, gyR) from the MPU placed
  "above_suspension" on the left and right (closest to a body-mounted pod); g and deg/s; 100 Hz (PVS rate).
- Split: leave-one-vehicle-out (3 folds). Model and window length chosen on an inner split inside the two training
  vehicles (train on one, validate on the other, both ways). Each test vehicle is scored once.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from perception.imu_surface import GaussianNB, features  # noqa: E402

DATA = ROOT / "data/incoming_2026-11-26/imu_public/pvs"
OUT = ROOT / "review/stage63"
RATE = 100.0
VEHICLE = {1: "VW Saveiro", 2: "VW Saveiro", 3: "VW Saveiro", 4: "Fiat Bravo", 5: "Fiat Bravo", 6: "Fiat Bravo",
           7: "Fiat Palio", 8: "Fiat Palio", 9: "Fiat Palio"}     # PVS README: 3 vehicles x 3 scenarios
PLACE = "above_suspension"
BUMP_FRAC = 0.3          # window is "bump" if >= 30 % of its samples are bump samples
EVENT_FRAC = 0.5         # pothole_proxy if >= 50 % of samples are bad_road (and no bump sample)


def read_columns(path, wanted):
    """Read only the wanted columns of a large CSV -> dict name -> float array (header names checked)."""
    with open(path, newline="") as f:
        r = csv.reader(f)
        head = next(r)
        missing = [w for w in wanted if w not in head]
        if missing:
            raise KeyError(f"{path.name}: missing columns {missing}; header has {head}")
        idx = [head.index(w) for w in wanted]
    arr = np.loadtxt(path, delimiter=",", skiprows=1, usecols=idx, ndmin=2)
    return {w: arr[:, k] for k, w in enumerate(wanted)}


def load_recording(n, data=DATA):
    """-> X (n, 6) [azL azR gxL gxR gyL gyR], labels dict (per sample, bool), speed (per sample)."""
    d = data / f"PVS {n}"
    ch = [f"acc_z_{PLACE}", f"gyro_x_{PLACE}", f"gyro_y_{PLACE}"]
    L = read_columns(d / "dataset_gps_mpu_left.csv", ch + ["speed"])
    R = read_columns(d / "dataset_gps_mpu_right.csv", ch)
    lab_names = ["no_speed_bump", "speed_bump_asphalt", "speed_bump_cobblestone", "good_road_left", "regular_road_left",
                 "bad_road_left", "good_road_right", "regular_road_right", "bad_road_right"]
    lab = read_columns(d / "dataset_labels.csv", lab_names)
    n_s = min(len(L["speed"]), len(R[ch[0]]), len(lab["no_speed_bump"]))
    G0 = 9.80665                                              # PVS accelerations are m/s^2 (z ~ 9.8); hub uses g
    X = np.c_[L[ch[0]][:n_s] / G0, R[ch[0]][:n_s] / G0, L[ch[1]][:n_s], R[ch[1]][:n_s], L[ch[2]][:n_s], R[ch[2]][:n_s]]
    labels = {k: v[:n_s] > 0.5 for k, v in lab.items()}
    labels["bump"] = labels["speed_bump_asphalt"] | labels["speed_bump_cobblestone"]
    return X, labels, L["speed"][:n_s]


def window_labels(labels, start, length, version):
    """Label of one window from per-sample labels, or None (ambiguous window -> dropped)."""
    s = slice(start, start + length)
    fb = labels["bump"][s].mean()
    if version == "A":
        if fb >= BUMP_FRAC:
            return "bump"
        return "no_bump" if fb == 0 else None
    if fb >= BUMP_FRAC:
        return "bump"
    if fb > 0:
        return None
    bad = (labels["bad_road_left"][s] | labels["bad_road_right"][s]).mean()
    good = (labels["good_road_left"][s] & labels["good_road_right"][s]).mean()
    if bad >= EVENT_FRAC:
        return "pothole_proxy"
    if good == 1.0:
        return "smooth"
    return None


def make_windows(recs, length, version, step=None):
    """recs: {n: (X, labels, speed)} -> F (features), y, rec_id, mean speed per window."""
    step = step or length // 2
    F, y, rid, sp = [], [], [], []
    for n, (X, lab, speed) in recs.items():
        for s0 in range(0, len(X) - length + 1, step):
            c = window_labels(lab, s0, length, version)
            if c is None:
                continue
            w = X[s0:s0 + length]
            if np.isnan(w).any():
                continue
            F.append(features(w)); y.append(c); rid.append(n); sp.append(float(np.nanmean(speed[s0:s0 + length])))
    return np.array(F), np.array(y), np.array(rid), np.array(sp)


def vehicle_folds(rec_ids):
    """Leave-one-vehicle-out: list of (test_vehicle, train_recs, test_recs). No recording is in both."""
    veh = sorted({VEHICLE[r] for r in rec_ids})
    out = []
    for v in veh:
        test = sorted(r for r in rec_ids if VEHICLE[r] == v)
        train = sorted(r for r in rec_ids if VEHICLE[r] != v)
        out.append((v, train, test))
    return out


def confusion(y, p, classes):
    m = np.zeros((len(classes), len(classes)), int)
    ix = {c: i for i, c in enumerate(classes)}
    for a, b in zip(y, p):
        m[ix[a], ix[b]] += 1
    return m


def scores(m, classes):
    rec = {c: (float(m[i, i] / m[i].sum()) if m[i].sum() else None) for i, c in enumerate(classes)}
    prec = {c: (float(m[i, i] / m[:, i].sum()) if m[:, i].sum() else None) for i, c in enumerate(classes)}
    acc = float(np.trace(m) / m.sum()) if m.sum() else None
    bal = float(np.mean([v for v in rec.values() if v is not None]))
    return {"accuracy": acc, "balanced_accuracy": bal, "recall": rec, "precision": prec}


def make_model(name):
    from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
    if name == "gnb_project":
        return GaussianNB()
    if name == "random_forest":
        return RandomForestClassifier(n_estimators=300, min_samples_leaf=2, class_weight="balanced", n_jobs=2, random_state=0)
    if name == "hist_gb":
        return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, class_weight="balanced", random_state=0)
    raise ValueError(name)


def balanced_fit(model, name, F, y):
    if name == "gnb_project":                     # project GNB has no class weights: balance by subsampling (seed 0)
        rng = np.random.default_rng(0)
        cls, cnt = np.unique(y, return_counts=True)
        k = cnt.min()
        idx = np.concatenate([rng.choice(np.nonzero(y == c)[0], k, replace=False) for c in cls])
        return model.fit(F[idx], y[idx])
    return model.fit(F, y)


def run(version, recs, lengths=(100, 200), models=("gnb_project", "random_forest", "hist_gb")):
    classes = ["bump", "no_bump"] if version == "A" else ["bump", "pothole_proxy", "smooth"]
    W = {L: make_windows(recs, L, version) for L in lengths}
    res = {"version": version, "classes": classes, "window_counts": {}, "folds": []}
    for L, (F, y, rid, sp) in W.items():
        res["window_counts"][f"{L}"] = {c: int((y == c).sum()) for c in classes}
    for veh, train, test in vehicle_folds(sorted(recs)):
        # inner selection inside the training vehicles only
        tv = sorted({VEHICLE[r] for r in train})
        best = None
        for L in lengths:
            F, y, rid, _ = W[L]
            for mname in models:
                bals = []
                for a, b in ((tv[0], tv[1]), (tv[1], tv[0])):
                    tr = np.isin(rid, [r for r in train if VEHICLE[r] == a])
                    va = np.isin(rid, [r for r in train if VEHICLE[r] == b])
                    if len(set(y[tr])) < len(classes) or not va.any():
                        continue
                    m = balanced_fit(make_model(mname), mname, F[tr], y[tr])
                    bals.append(scores(confusion(y[va], m.predict(F[va]), classes), classes)["balanced_accuracy"])
                if bals and (best is None or np.mean(bals) > best[0]):
                    best = (float(np.mean(bals)), L, mname)
        _, L, mname = best
        F, y, rid, sp = W[L]
        tr, te = np.isin(rid, train), np.isin(rid, test)
        assert not set(rid[tr]) & set(rid[te])
        m = balanced_fit(make_model(mname), mname, F[tr], y[tr])
        p = m.predict(F[te])
        cm = confusion(y[te], p, classes)
        fold = {"test_vehicle": veh, "test_recordings": test, "train_recordings": train, "chosen_window": L,
                "chosen_model": mname, "inner_val_balanced_acc": best[0], "test_windows": int(te.sum()),
                "confusion": cm.tolist(), **scores(cm, classes),
                "test_speed_mps_median": float(np.nanmedian(sp[te]))}
        # all candidate models on the same test fold, reported for information only (not used for selection)
        fold["all_models_test_balanced_acc_info_only"] = {}
        for mn in models:
            mm = balanced_fit(make_model(mn), mn, F[tr], y[tr])
            fold["all_models_test_balanced_acc_info_only"][mn] = scores(confusion(y[te], mm.predict(F[te]), classes), classes)["balanced_accuracy"]
        res["folds"].append(fold)
        print(version, veh, L, mname, fold["accuracy"], fold["balanced_accuracy"], flush=True)
    res["mean_accuracy"] = float(np.mean([f["accuracy"] for f in res["folds"]]))
    res["mean_balanced_accuracy"] = float(np.mean([f["balanced_accuracy"] for f in res["folds"]]))
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    recs = {}
    info = {}
    for n in range(1, 10):
        X, lab, speed = load_recording(n)
        recs[n] = (X, lab, speed)
        info[n] = {"vehicle": VEHICLE[n], "samples": len(X), "minutes": round(len(X) / RATE / 60, 1),
                   "bump_samples": int(lab["bump"].sum()), "bad_left": int(lab["bad_road_left"].sum()),
                   "bad_right": int(lab["bad_road_right"].sum()), "speed_median": float(np.nanmedian(speed)),
                   "az_mean": float(np.nanmean(X[:, 0])), "gx_std": float(np.nanstd(X[:, 2]))}
        print(n, info[n], flush=True)
    out = {"label": "PUBLIC-DATA STUDY (PVS) - NOT A6 EVIDENCE", "recordings": info,
           "A": run("A", recs), "B_assumption_pothole_proxy": run("B", recs)}
    (OUT / "imu_public_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("DONE")


if __name__ == "__main__":
    main()
