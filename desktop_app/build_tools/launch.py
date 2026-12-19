"""Entry point of the packaged GP36 Station.exe. A start-up failure is written to startup_error.txt beside the exe
(the windowed exe has no console)."""
import multiprocessing
import sys
import traceback
from pathlib import Path

if __name__ == "__main__":
    multiprocessing.freeze_support()
    try:
        from gp36station.app import main
        rc = main()
    except SystemExit:
        raise
    except BaseException:
        p = Path(sys.executable).resolve().parent / "startup_error.txt"
        p.write_text(traceback.format_exc(), encoding="utf-8")
        rc = 1
    sys.exit(rc)
