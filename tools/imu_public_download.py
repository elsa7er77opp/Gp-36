"""Download the PVS CSV files needed for the IMU public-data study (owner approval 2026-11-26, cap 5 GB).

Source: authors' public share on Arquivos UFSC (linked from github.com/jefmenegazzo/Intelligent-Vehicle-Perception-
Based-on-Inertial-Sensing-and-Artificial-Intelligence), licence CC BY-NC-ND 4.0. Videos are NOT downloaded.
Each file is checked against the size in the server listing; existing complete files are skipped.
Output: data/incoming_2026-11-26/imu_public/pvs/PVS <n>/... and download_report.json.
Run: venv\\Scripts\\python.exe -I tools\\imu_public_download.py
"""
import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/incoming_2026-11-26/imu_public/pvs"
SHARE = "55ee83c2c9d647eaa252"
BASE = "https://arquivos.ufsc.br"
WANT = ["dataset_gps_mpu_left.csv", "dataset_gps_mpu_right.csv", "dataset_labels.csv",
        "dataset_settings_left.csv", "dataset_settings_right.csv"]
CAP = 5_000_000_000
UA = {"User-Agent": "research-data-download/1.0"}


def curl(url, dst=None, timeout=600):
    """curl.exe (Windows built-in); urllib could not connect to this server from this laptop while curl could."""
    import subprocess
    cmd = ["curl.exe", "-s", "-L", "--fail", "-4", "--max-time", str(timeout), "-A", UA["User-Agent"], url]
    if dst:
        cmd += ["-o", str(dst)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        raise IOError(f"curl exit {r.returncode}")
    return r.stdout


def listing(folder):
    q = urllib.parse.quote(folder)
    for attempt in range(6):
        try:
            return json.loads(curl(f"{BASE}/api/v2.1/share-links/{SHARE}/dirents/?path={q}", timeout=180))["dirent_list"]
        except Exception as e:  # the UFSC server is slow at times
            print(f"listing retry {attempt + 1} {folder}: {e}", flush=True)
            time.sleep(20)
    sys.exit(f"BLOCKED: cannot list {folder}")


def main():
    if shutil.disk_usage(ROOT).free < 20e9:
        sys.exit("BLOCKED: less than 20 GB free")
    plan = []
    for n in range(1, 10):
        for d in listing(f"/PVS {n}"):
            if d["file_name"] in WANT:
                plan.append(d)
    total = sum(d["size"] for d in plan)
    print(f"{len(plan)} files, {total:,} bytes planned (cap {CAP:,})", flush=True)
    if total > CAP:
        sys.exit("BLOCKED: plan exceeds the 5 GB cap")
    rep = {"source": f"{BASE}/d/{SHARE}/", "licence": "CC BY-NC-ND 4.0", "files": [], "planned_bytes": total}
    for d in plan:
        dst = OUT / d["file_path"].lstrip("/")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and dst.stat().st_size == d["size"]:
            rep["files"].append({"path": d["file_path"], "bytes": d["size"], "status": "present"})
            continue
        url = f"{BASE}/d/{SHARE}/files/?p={urllib.parse.quote(d['file_path'])}&dl=1"
        for attempt in range(6):
            try:
                tmp = dst.with_suffix(dst.suffix + ".part")
                curl(url, tmp, timeout=900)
                if tmp.stat().st_size != d["size"]:
                    raise IOError(f"size {tmp.stat().st_size} != {d['size']}")
                tmp.replace(dst)
                break
            except Exception as e:  # retry, then report
                print(f"retry {attempt + 1} {d['file_path']}: {e}", flush=True)
                time.sleep(5)
        ok = dst.exists() and dst.stat().st_size == d["size"]
        rep["files"].append({"path": d["file_path"], "bytes": d["size"], "status": "ok" if ok else "FAILED"})
        print(("ok " if ok else "FAILED ") + d["file_path"], flush=True)
    rep["downloaded_bytes"] = sum(f["bytes"] for f in rep["files"] if f["status"] in ("ok", "present"))
    rep["failed"] = [f["path"] for f in rep["files"] if f["status"] == "FAILED"]
    (OUT / "download_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("DONE", rep["downloaded_bytes"], "bytes; failed:", rep["failed"])


if __name__ == "__main__":
    main()
