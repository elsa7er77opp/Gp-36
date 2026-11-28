"""Stage 62: fetch the Vilnius dataset export from Roboflow Universe (CC BY 4.0).

Writes only to data/incoming_2026-11-23/rf_vilnius_full/. Stops before the 12 GB
incoming cap is exceeded. Does not touch any existing dataset. Never prints the key
or a signed URL.

Key: ROBOFLOW_API_KEY, or %USERPROFILE%/.gp36_secrets/roboflow_key.txt (outside the repo).

  python -I tools/stage62_get_vilnius.py --info
  python -I tools/stage62_get_vilnius.py --download [--version N]
"""
import argparse
import json
import os
import sys
import time
import zipfile
from pathlib import Path, PurePosixPath

import requests

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "data" / "incoming_2026-11-23"
OUT = INCOMING / "rf_vilnius_full"
CAP = 12_000_000_000  # Ahmed approved 12 GB total for data/incoming_2026-11-23 for Vilnius (2026-11-23)
API = "https://api.roboflow.com/vilnius-tech-tlkc/potholes-manholes-speedbumps"
FORMAT = "yolov8"
ALLOWED = {".jpg", ".jpeg", ".png", ".txt", ".yaml", ".yml"}


def key():
    k = os.environ.get("ROBOFLOW_API_KEY", "").strip()
    f = Path.home() / ".gp36_secrets" / "roboflow_key.txt"
    if not k and f.exists():
        k = f.read_text(encoding="ascii").strip()
    if not k:
        sys.exit("BLOCKED: no Roboflow key found. Nothing was downloaded.")
    return k


def get_json(url, k):
    try:
        r = requests.get(url, params={"api_key": k}, timeout=60)
    except requests.RequestException as e:
        sys.exit(f"BLOCKED: network error ({type(e).__name__}).")
    if r.status_code != 200:
        sys.exit(f"BLOCKED: Roboflow returned HTTP {r.status_code}.")
    return r.json()


def used():
    return sum(p.stat().st_size for p in INCOMING.rglob("*") if p.is_file())


def latest(info):
    v = [int(str(x["id"]).rsplit("/", 1)[-1]) for x in info.get("versions", [])]
    if not v:
        sys.exit("BLOCKED: the project lists no versions.")
    return max(v), sorted(v)


def export_link(ver, k):
    for _ in range(20):
        d = get_json(f"{API}/{ver}/{FORMAT}", k)
        link = (d.get("export") or {}).get("link")
        if link:
            return link
        print("export is being prepared, waiting 30 s", flush=True)
        time.sleep(30)
    sys.exit("BLOCKED: export was not ready after 10 minutes.")


def fetch(link, dest, room):
    part = dest.with_suffix(".part")
    try:
        with requests.get(link, stream=True, timeout=120) as r:
            if r.status_code != 200:
                sys.exit(f"BLOCKED: download returned HTTP {r.status_code}.")
            size = int(r.headers.get("Content-Length") or 0)
            print(f"archive bytes: {size or 'unknown'}; room under cap: {room}", flush=True)
            if size > room:
                sys.exit("BLOCKED: archive exceeds the 12 GB cap. Nothing was saved.")
            got = 0
            with open(part, "wb") as f:
                for c in r.iter_content(1024 * 1024):
                    got += len(c)
                    if got > room:
                        f.close()
                        sys.exit(f"BLOCKED: passed the cap. Partial file kept: {part}")
                    f.write(c)
    except requests.RequestException as e:
        sys.exit(f"BLOCKED: download error ({type(e).__name__}). Partial file: {part}")
    part.rename(dest)
    return got


def extract(zpath):
    dest = OUT / "extracted"
    if dest.exists():
        sys.exit("BLOCKED: extracted/ already exists. Nothing was overwritten.")
    with zipfile.ZipFile(zpath) as z:
        members, skipped = [], 0
        for m in z.infolist():
            if m.is_dir():
                continue
            p = PurePosixPath(m.filename.replace("\\", "/"))
            if p.is_absolute() or ".." in p.parts or ":" in m.filename or p.suffix.lower() not in ALLOWED:
                skipped += 1
                continue
            members.append((m, p))
        total = sum(m.file_size for m, _ in members)
        if used() + total > CAP:
            sys.exit(f"BLOCKED: extracting {total} bytes would pass the 12 GB cap. Archive kept.")
        for m, p in members:
            t = dest.joinpath(*p.parts)
            t.parent.mkdir(parents=True, exist_ok=True)
            with z.open(m) as a, open(t, "wb") as b:
                while c := a.read(1024 * 1024):
                    b.write(c)
    return len(members), skipped, total


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--info", action="store_true")
    g.add_argument("--download", action="store_true")
    ap.add_argument("--version", type=int)
    a = ap.parse_args()
    k = key()
    info = get_json(API, k)
    project = info.get("project", {})
    newest, all_v = latest(info)
    ver = a.version or newest
    if ver not in all_v:
        sys.exit(f"BLOCKED: version {ver} not in {all_v}.")
    print(json.dumps({"images": project.get("images"), "classes": project.get("classes"),
                      "license": project.get("license"), "versions": all_v, "selected": ver,
                      "incoming_used_bytes": used(), "cap_bytes": CAP}, indent=1))
    if a.info:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    zpath = OUT / f"vilnius_v{ver}_{FORMAT}.zip"
    if zpath.exists():
        sys.exit(f"BLOCKED: {zpath.name} already exists. Nothing was overwritten.")
    got = fetch(export_link(ver, k), zpath, CAP - used())
    n, skipped, total = extract(zpath)
    report = {"source": API.replace("api.roboflow.com", "universe.roboflow.com"), "license": project.get("license"),
              "version": ver, "format": FORMAT, "archive_bytes": got, "files_extracted": n,
              "files_skipped": skipped, "extracted_bytes": total, "label_qa": "not done", "leak_check": "not done"}
    (OUT / "download_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
