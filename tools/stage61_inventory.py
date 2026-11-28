"""Stage 61 (P8.3) - READ-ONLY project inventory, compared with the previous one (2026-11-20 proposal + 2026-11-21 cleanup).

Never deletes, moves or overwrites. Any file whose name starts with 'secrets' (e.g. secrets.h) is excluded from
every output (not listed, not hashed, not counted by name). venv/ and .git/ are sized only, not listed per file.
Outputs in --out (refuses if it exists):
  sizes.csv            depth 1 and depth 2 sizes (MB), file counts, newest date
  duplicates.csv       files > 1 MB with identical sha256 in more than one place (hashed only when size+name collide)
  stale_refs.csv       paths mentioned in control docs / bats / configs that do not exist
  incomplete.csv       runs without best.pt, *.failed markers, train runs without .done, zero-byte files, empty dirs
"""
import argparse, csv, hashlib, os, re, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_LIST = {"venv", ".git"}


def is_secret(name):
    return name.lower().startswith("secrets")


def walk(base):
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if not (Path(dp) == ROOT and d in SKIP_LIST)]
        for f in fn:
            if is_secret(f):
                continue
            p = Path(dp) / f
            try:
                st = p.stat()
            except OSError:
                continue
            yield p, st


def dir_size(p):
    b = n = mt = 0
    for dp, _, fn in os.walk(p):
        for f in fn:
            if is_secret(f):
                continue
            try:
                st = os.stat(os.path.join(dp, f))
            except OSError:
                continue
            b += st.st_size; n += 1; mt = max(mt, st.st_mtime)
    return b, n, mt


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} exists - not overwritten")
    out.mkdir(parents=True)
    t0 = time.time()

    # sizes
    with open(out / "sizes.csv", "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["path", "depth", "MB", "files", "newest"])
        for e in sorted(ROOT.iterdir()):
            if is_secret(e.name):
                continue
            items = [(e, 1)]
            if e.is_dir() and e.name not in SKIP_LIST:
                items += [(c, 2) for c in sorted(e.iterdir()) if not is_secret(c.name)]
            for p, d in items:
                if p.is_file():
                    st = p.stat(); b, n, mt = st.st_size, 1, st.st_mtime
                else:
                    b, n, mt = dir_size(p)
                wr.writerow([p.relative_to(ROOT).as_posix(), d, round(b / 1e6, 1), n,
                             time.strftime("%Y-%m-%d", time.localtime(mt)) if mt else ""])

    # file index
    files = list(walk(ROOT))
    by_key = defaultdict(list)
    zero = []
    for p, st in files:
        if st.st_size == 0:
            zero.append(p)
        if st.st_size > 1_000_000 and p.suffix.lower() != ".npy":
            by_key[(p.name, st.st_size)].append(p)
    with open(out / "duplicates.csv", "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["sha256_12", "MB", "copies", "paths"])
        for (name, size), ps in sorted(by_key.items(), key=lambda kv: -kv[0][1] * len(kv[1])):
            if len(ps) < 2:
                continue
            groups = defaultdict(list)
            for p in ps:
                groups[sha(p)].append(p)
            for h, g in groups.items():
                if len(g) > 1:
                    wr.writerow([h[:12], round(size / 1e6, 1), len(g), " | ".join(x.relative_to(ROOT).as_posix() for x in g)])

    # stale references in control files
    ctrl = [ROOT / n for n in ("00_START_HERE.md", "PROJECT_STATE.md", "PROJECT_PLAN.md", "AGENTS.md", "CLAUDE.md")]
    ctrl += sorted((ROOT / "bat").glob("*.bat")) + sorted((ROOT / "perception").glob("*.yaml"))
    ctrl += [ROOT / "hardware/docs/DEVKIT_SETUP.md", ROOT / "hardware/wiring/WIRING.md"]
    pat = re.compile(r"(?<![\w/.-])((?:runs|data|review|tools|perception|hardware|bat|tests|gp36data|deliverables|docs|archive|weights|PROJECT_FILES|UPLOAD_DRIVE_2026-11-22)[\\/][\w./\\{}*,-]+)")
    with open(out / "stale_refs.csv", "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["referenced_in", "path"])
        for c in ctrl:
            if not c.exists():
                wr.writerow(["(control file missing)", c.relative_to(ROOT).as_posix()]); continue
            seen = set()
            for m in pat.findall(c.read_text(errors="replace")):
                ref = m.replace("\\", "/").rstrip(".,):`'\"")
                if any(ch in ref for ch in "*{}") or ref in seen or "<" in ref:
                    continue
                seen.add(ref)
                if not (ROOT / ref).exists():
                    wr.writerow([c.relative_to(ROOT).as_posix(), ref])

    # incomplete artifacts
    with open(out / "incomplete.csv", "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["kind", "path"])
        det = ROOT / "runs/detect"
        if det.exists():
            for d in sorted(det.iterdir()):
                if (d / "weights").is_dir() and not (d / "weights/best.pt").exists():
                    wr.writerow(["train run without weights/best.pt", d.relative_to(ROOT).as_posix()])
        for p in sorted((ROOT / "runs").glob("*.failed")):
            wr.writerow(["failed marker", p.relative_to(ROOT).as_posix()])
        for p in sorted((ROOT / "runs").glob("*_train.log")):
            stem = p.name[: -len("_train.log")]
            if not (ROOT / "runs" / f"{stem}_train.done").exists() and not (ROOT / "runs" / f"{stem}_train.failed").exists():
                wr.writerow(["train log without .done/.failed", p.relative_to(ROOT).as_posix()])
        for p in zero:
            wr.writerow(["zero-byte file", p.relative_to(ROOT).as_posix()])
        for dp, dn, fn in os.walk(ROOT):
            dn[:] = [d for d in dn if not (Path(dp) == ROOT and d in SKIP_LIST)]
            if not dn and not fn:
                wr.writerow(["empty dir", Path(dp).relative_to(ROOT).as_posix()])
    print(f"files listed {len(files)}, seconds {time.time() - t0:.0f} -> {out}")


if __name__ == "__main__":
    main()
