"""Stage 62: download the two approved round 2 datasets. No training, no change to existing data.

Targets: data/incoming_2026-11-23/rf_speedbump_v15/ and data/incoming_2026-11-23/hrp4k/.
The two folders together may hold at most 18,000,000,000 bytes (Ahmed's approval, PROJECT_LOG.md).
Interrupted downloads resume from the .part file. The Roboflow key and signed URLs are never printed.
"""
import hashlib
import json
import sys
import time
import zipfile
from pathlib import Path, PurePosixPath

import requests

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "data/incoming_2026-11-23"
SPEED = INCOMING / "rf_speedbump_v15"
HRP = INCOMING / "hrp4k"
CAP = 18_000_000_000
ALLOWED = {".jpg", ".jpeg", ".png", ".txt", ".yaml", ".yml", ".json", ".csv", ".md", ".xml"}
UA = {"User-Agent": "dataset-download-script"}


def used():
    return sum(p.stat().st_size for d in (SPEED, HRP) if d.exists() for p in d.rglob("*") if p.is_file())


def fetch(url, dest, size=None):
    if dest.exists():
        return dest.stat().st_size
    part = dest.with_name(dest.name + ".part")
    for attempt in range(1, 9):
        have = part.stat().st_size if part.exists() else 0
        head = {**UA, "Range": f"bytes={have}-"} if have else UA
        try:
            with requests.get(url, headers=head, stream=True, timeout=(30, 120)) as r:
                if r.status_code == 416 and size == have:
                    break
                if r.status_code not in (200, 206):
                    sys.exit(f"BLOCKED: {dest.name} returned HTTP {r.status_code}.")
                if have and r.status_code == 200:
                    sys.exit(f"BLOCKED: server cannot resume {dest.name}. Partial file kept.")
                total = have + int(r.headers.get("Content-Length") or 0)
                if size and total != size:
                    sys.exit(f"BLOCKED: {dest.name} size {total} differs from expected {size}.")
                if used() - have + total > CAP:
                    sys.exit(f"BLOCKED: {dest.name} would pass the 18 GB allowance. Nothing more saved.")
                last = time.time()
                with open(part, "ab") as f:
                    for c in r.iter_content(1024 * 1024):
                        f.write(c)
                        have += len(c)
                        if time.time() - last > 60:
                            print(f"{dest.name}: {have} / {total} bytes", flush=True)
                            last = time.time()
                if have == total:
                    break
        except requests.RequestException as e:
            print(f"{dest.name}: attempt {attempt} interrupted ({type(e).__name__}), resuming", flush=True)
            time.sleep(min(60, attempt * 10))
    else:
        sys.exit(f"BLOCKED: {dest.name} did not finish. Partial file kept.")
    part.rename(dest)
    return dest.stat().st_size


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        while c := f.read(8 * 1024 * 1024):
            h.update(c)
    return h.hexdigest()


def extract(zpath, dest):
    if dest.exists():
        sys.exit(f"BLOCKED: {dest} already exists. Nothing was overwritten.")
    with zipfile.ZipFile(zpath) as z:
        keep, skipped = [], []
        for m in z.infolist():
            if m.is_dir():
                continue
            p = PurePosixPath(m.filename.replace("\\", "/"))
            if p.is_absolute() or ".." in p.parts or ":" in m.filename or p.suffix.lower() not in ALLOWED:
                skipped.append(m.filename)
            else:
                keep.append((m, p))
        total = sum(m.file_size for m, _ in keep)
        if used() + total > CAP:
            sys.exit(f"BLOCKED: extracting {total} bytes would pass the 18 GB allowance. Archive kept.")
        for m, p in keep:
            t = dest.joinpath(*p.parts)
            t.parent.mkdir(parents=True, exist_ok=True)
            with z.open(m) as a, open(t, "wb") as b:
                while c := a.read(1024 * 1024):
                    b.write(c)
    return {"files_extracted": len(keep), "extracted_bytes": total, "files_skipped": len(skipped), "skipped_sample": skipped[:10]}


def speed():
    if (SPEED / "download_report.json").exists():
        return
    key = (Path.home() / ".gp36_secrets/roboflow_key.txt").read_text(encoding="ascii").strip()
    try:
        r = requests.get("https://api.roboflow.com/speed-bump-detection/speed-bump-detection-se0eh/15/yolov8",
                         params={"api_key": key}, timeout=60)
    except requests.RequestException as e:
        sys.exit(f"BLOCKED: Roboflow network error ({type(e).__name__}).")
    if r.status_code != 200:
        sys.exit(f"BLOCKED: Roboflow returned HTTP {r.status_code}.")
    link = (r.json().get("export") or {}).get("link")
    if not link:
        sys.exit("BLOCKED: Roboflow export link is not ready.")
    SPEED.mkdir(parents=True, exist_ok=True)
    z = SPEED / "speed_bump_detection_v15_yolov8.zip"
    got = fetch(link, z, 110_752_758)
    rep = {"source": "https://universe.roboflow.com/speed-bump-detection/speed-bump-detection-se0eh/dataset/15",
           "license": "CC BY 4.0", "archive_bytes": got, **extract(z, SPEED / "extracted"), "label_qa": "not done", "leak_check": "not done"}
    (SPEED / "download_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1), flush=True)


def hrp():
    if (HRP / "download_report.json").exists():
        return
    try:
        r = requests.get("https://zenodo.org/api/records/17522874", headers=UA, timeout=60)
    except requests.RequestException as e:
        sys.exit(f"BLOCKED: Zenodo network error ({type(e).__name__}).")
    if r.status_code != 200:
        sys.exit(f"BLOCKED: Zenodo returned HTTP {r.status_code}.")
    d = r.json()
    if d["metadata"]["license"]["id"].lower() != "cc-by-4.0":
        sys.exit("BLOCKED: Zenodo licence changed.")
    f = next(x for x in d["files"] if x["key"] == "HRP4K.zip")
    HRP.mkdir(parents=True, exist_ok=True)
    z = HRP / "HRP4K.zip"
    got = fetch(f["links"]["self"], z, int(f["size"]))
    want = f["checksum"].split(":", 1)[1]
    have = md5(z)
    if have != want:
        sys.exit("BLOCKED: HRP4K.zip MD5 does not match Zenodo. Archive kept, not extracted.")
    rep = {"source": "https://doi.org/10.5281/zenodo.17522874", "license": "CC BY 4.0", "archive_bytes": got, "md5": have,
           "md5_verified": True, **extract(z, HRP / "extracted"), "label_qa": "not done", "leak_check": "not done"}
    (HRP / "download_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1), flush=True)


if __name__ == "__main__":
    speed()
    hrp()
    print("ALL DONE; target bytes:", used(), flush=True)
