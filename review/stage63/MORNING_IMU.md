# Morning report - IMU public-data lane (2026-11-26)

**PUBLIC-DATA STUDY, NOT A6 EVIDENCE.** Details: `review/stage63/IMU_PUBLIC_RESULTS.md`.

- Done: PVS downloaded from the authors' UFSC share (45 CSVs, 1,301,206,774 bytes < 5 GB cap; videos skipped); RSC-IoT
  skipped because IEEE DataPort requires a paid subscription. Separate venv `%USERPROFILE%\.venvs\gp36_imu` (scikit-learn
  1.9.1, scipy 1.18.1). New code `tools/imu_public_download.py`, `tools/imu_public_eval.py`; tests
  `tests/test_imu_public_eval.py` 5/5 OK (loader, sample-based window labels, leave-one-vehicle-out no-leak).
- Numbers (leave-one-vehicle-out, model + window chosen inside the training vehicles, each test vehicle once,
  `review/stage63/imu_public_results.json`): version A bump vs no_bump mean accuracy 0.781, balanced 0.747; bump recall
  0.437-0.961 but bump precision 0.048-0.775. Version B (ASSUMPTION: bad_road as pothole proxy) mean accuracy 0.781,
  balanced 0.737; Fiat Palio fold 0.535.
- Literature: ETLNet (arXiv 2412.04990) reports 98.84 % val accuracy / F1 99.33 % for speed bumps on PVS with an
  unstated, class-balanced split - not comparable to our vehicle-held-out, imbalanced test.
- Issues: PVS has no pothole label; cars at 5-9 m/s vs our <= 1 m/s; strong cross-vehicle shift; UFSC server timeouts.
- Decision needed: none now. One next action: when the MPU6050s arrive, record 3 sessions with per-sample event marks
  following section 8 of IMU_PUBLIC_RESULTS.md.
