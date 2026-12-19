import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QSG_RENDER_LOOP", "basic")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from gp36station import paths  # noqa: E402

ROOT = paths.find_project_root(APP)
paths.add_project_to_path(ROOT)


@pytest.fixture(scope="session")
def root():
    return ROOT


@pytest.fixture(scope="session")
def panel_cls():
    from control_panel import ControlPanel
    return ControlPanel
