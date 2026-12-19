# GP36 Station - progress (resume point)

Task: `desktop_app/PROMPT_CLAUDE_CODE_desktop_app_2026-12-17.md` (phases 1-8). Started 2026-12-17 ~22:30 by Claude Code,
Ahmed away. Approvals = those written in the prompt (confirmed by Ahmed in chat when he started this session).

## Current phase
Phases 1-8 done (2026-12-18 ~16:45). README.md and REPORT.md written. Waiting for Ahmed (real hardware).

## Done (with evidence)
- Phase 1: `desktop_app/DESIGN.md` - concept, tokens, sketches, process diagram, feature -> screen -> source -> test table.
- Phase 2 (skeleton + demo): `gp36station/` package; `--demo` = HubSim + fake test03 feed + fake MJPEG camera process,
  all SIMULATED. 10 min soak `evidence/phase2_soak_600s.json`: 60 log rows, exceptions 0 in every row, threads 9 flat,
  RSS 248.9 MB at 15 s -> 290.0 MB at 405 s -> 287.8 MB at 585 s (rise in the first ~5 min = plot history deques
  filling to their 15 000-point cap, then flat). Kill tests `tests/test_station_faults.py` (camera, serial, hub -> STOP).
- Phase 3 (live + worker): worker in the main venv, frames through shared memory. `evidence/phase3_worker_match.txt`
  (6 frames, 17 detections, all equal to direct `CombinedDetector.predict`, CPU). Kill + restart:
  `tests/test_worker.py::test_kill_and_restart` (slow marker). UI: System > Health "Restart worker", Live page button.
- Phase 4 (sensors, camera, guided tests): `tests/test_guided_tests.py` - tape, zero offset, tilt, encoder each save
  CSV + PNG + PDF from the demo sources; mean / sd / error equal numpy on the raw samples read back from the CSV.
- Phase 5 (sessions, evidence, system): `tests/test_session_format.py` - files + meta; replay picture vs telemetry at
  420 cursor times: 0 frames apart; MP4 (cv2 reads all frames), CSV, PDF open; hard-killed recording recovered (half
  line dropped, every indexed frame decodes). `tests/test_ui_flows.py` (pytest-qt, real QML window): starts in STOP,
  Ctrl+1..7, Space STOP on every page / in a text field / with the RESUME dialog open, two-step RESUME, record ->
  library -> replay, Evidence refuses 'passed', no QML warnings.
- Test run 2026-12-18: `pytest tests -m "not slow"` 42 passed (31.6 s).
- Phase 6 (design pass): `screens/before/` and `screens/after/` (116 shots each: 2 themes x 1366x768 / 1920x1080 /
  1280x720 logical at the laptop's 150 % scaling, + an empty run per theme). 27 faults found and fixed:
  `screens/FAULTS.md`. Contrast: 25 text/surface pairs, all AA (`evidence/contrast_check.txt`). 0 QML warnings in
  the `after` logs.
- Phase 7 (exe): `dist/GP36 Station/GP36 Station.exe` (PyInstaller folder build, icon + version 0.1.0, 361 MB),
  `build_exe.bat`, `Create shortcut.bat` (Desktop + Start menu, no admin). Exe smoke test of all 7 pages with
  `--demo`: `evidence/phase7_exe_smoke.json` all_pages_ok true, errors [], worker ready (cpu).
- Code review (engineering:code-review) of core/sources/worker/ui: fixed (a) unbounded plot grid loop (hung the exe,
  found with a faulthandler dump), (b) perception state kept after the camera went away, (c) disconnecting a source
  did not latch STOP (D8), (d) record-stop toast crash when the disk limit stopped first. 42 fast tests pass.
- UI speed work: plot history by binary search, cosmetic 1 px pens on screen (`build/bench_lines.py`: 0.03 vs
  1.4 ms per 200-point line), plot tick 15 Hz. Before/after: `evidence/perf_ui_1366.json` -> `perf_ui_1366_c.json`.

## Decisions
- D1 GPU: inside Claude Code's sandbox `torch.cuda.is_available()` returns False and `nvidia-smi` is refused
  (permission). The worker uses CUDA when visible, else CPU. Tonight's inference checks therefore run on CPU; GPU speed
  must be measured by Ahmed when he starts the program himself.
- D2 Existing tests: the main `venv` has no pytest (`desktop_app/baseline_tests_before.txt`). Installing into the main
  venv is outside this task, so `hardware/tests` and `tests/test_control_panel.py` are run with `desktop_app/.venv`
  (which has pytest; the tests need only the standard library + the project files).
- D3 Video recording = camera JPEG frames as they arrive (`video.mjpg` + index), MP4 only on export.
- D4 A2 measured from laptop receive time to decision (capture time is not available from MJPEG); delay wizard covers
  capture-to-screen.

- D5 Paint latency is counted once per frame (receive -> first paint of that frame); repaints of an old frame for a
  new box are not counted (they inflated the first soak value, 69 ms p95).
- D6 `QSG_RENDER_LOOP=basic`: Python-painted items paint on the GUI thread (the threaded loop deadlocked on the GIL
  during grabWindow). Still GPU rendered.
- D7 Main.qml must not have a property named like a context property (`pages` shadowed the controllers) - renamed.

- D8 (review) Disconnecting a source on purpose latches STOP (no driving on old data) but is not a fault, so the
  normal two-step RESUME works. `tests/test_station_faults.py::test_disconnect_latches_stop_but_is_not_a_fault`.
- D9 Exe excludes Qt WebEngine / WebView / PDF / 3D (not used; no web view in this program): 582 MB -> 361 MB.
- D10 Plots repaint at 15 Hz (data arrives at 5-12.5 Hz) to leave frame time for the picture.
- D11 Own temporary files removed (exact paths): `build/dist_debug`, `build/work_debug` (debug console exe, 379 MB).

## Blocked
(none)

## Phase 8 (done)
- 1-hour SIMULATED recording without loss (`evidence/phase8_record_1h.json`, `_verify.json`); exe rebuilt
  with the review fixes and smoke-tested again (all 7 pages ok); start 831-999 ms warm
  (`evidence/phase8_start_times.txt`); `pytest tests` 44 passed incl. slow; existing tests after: 36 + 5 subtests,
  10 passed. README.md, REPORT.md; one entry each in PROJECT_LOG.md / PROJECT_STATE.md.

## Next step
Ahmed: run `Create shortcut.bat`, then the 3 hardware checks at the end of REPORT.md (each needs his OK).
