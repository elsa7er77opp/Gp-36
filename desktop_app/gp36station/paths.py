"""Where things are: the GP36_AI project folder (read-only for this program), the app data folder (sessions,
settings, logs, crash reports) and the main venv python used by the perception worker."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

MARKERS = ("perception/detectors.py", "tools/control_panel.py", "hardware/laptop/hub_link.py")


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Folder of the exe (frozen) or of desktop_app (source)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def looks_like_project(p: Path) -> bool:
    return all((p / m).is_file() for m in MARKERS)


def find_project_root(start: Path | None = None, remembered: str | None = None) -> Path | None:
    """GP36_ROOT env var, then the remembered folder, then walk up from the program folder."""
    for cand in (os.environ.get("GP36_ROOT"), remembered):
        if cand and looks_like_project(Path(cand)):
            return Path(cand).resolve()
    p = (start or app_dir()).resolve()
    for q in [p, *p.parents]:
        if looks_like_project(q):
            return q
    return None


def data_dir(root: Path | None) -> Path:
    """desktop_app/station_data inside the project (all files this program writes stay in desktop_app/)."""
    base = (root / "desktop_app") if root else app_dir()
    d = base / "station_data"
    d.mkdir(parents=True, exist_ok=True)
    return d


def settings_file() -> Path:
    """Small settings file beside the program (remembers the project folder, window, addresses)."""
    return app_dir() / "station_settings.json"


def load_settings() -> dict:
    try:
        return json.loads(settings_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_settings(d: dict) -> None:
    f = settings_file()
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2), encoding="utf-8")
    os.replace(tmp, f)


def worker_python(root: Path) -> Path:
    return root / "venv" / "Scripts" / "python.exe"


def add_project_to_path(root: Path) -> None:
    for sub in ("", "tools", os.path.join("hardware", "laptop")):
        p = str(root / sub) if sub else str(root)
        if p not in sys.path:
            sys.path.insert(0, p)
