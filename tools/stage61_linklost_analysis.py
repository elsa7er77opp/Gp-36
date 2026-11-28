"""Stage 61 (P3.1) - read-only analysis of LINK_LOST episodes in Stage 60 ESP link demo logs.

For each episode where the ESP status 'reasons' gains bit 2 (LINK_LOST):
  last_ok        last status before the episode without LINK_LOST (ESP t_us, cmd_age_ms)
  first_lost     first status with LINK_LOST (ESP t_us, cmd_age_ms)
  last_cmd_esp   ESP time of the last command received = first_lost.t_us/1000 - first_lost.cmd_age_ms
  onset window   LINK_LOST began between last_ok.t_us and first_lost.t_us (ESP clock, status every 20 ms)
  delay          first_lost.t_us/1000 - last_cmd_esp  (= cmd_age_ms at the first LINK_LOST status): upper bound of
                 time from the last received command to the ESP's own STOP decision (status granularity <= 20 ms)
  lower bound    last_ok.t_us/1000 - last_cmd_esp
  laptop gap     laptop receive-time gap around the episode (status packets not arriving)
Uses ESP clock for ESP-side times (no clock conversion). Simulation/analysis only; LED board, no motors.
"""
import csv, json, sys
from pathlib import Path

LINK_LOST = 2


def episodes(rows):
    out, prev = [], None
    for i, r in enumerate(rows):
        lost = int(r["reasons"]) & LINK_LOST
        if lost and (prev is None or not int(prev["reasons"]) & LINK_LOST):
            j = i
            while j + 1 < len(rows) and int(rows[j + 1]["reasons"]) & LINK_LOST:
                j += 1
            end = rows[j + 1] if j + 1 < len(rows) else None
            out.append((prev, r, rows[j], end, i, j))
        prev = r
    return out


def main(run_dirs, out_md, out_csv):
    recs = []
    for d in run_dirs:
        rows = list(csv.DictReader(open(Path(d) / "esp_status.csv")))
        for prev, first, last, end, i, j in episodes(rows):
            t_first = int(first["t_us"]) / 1000
            age = int(first["cmd_age_ms"])
            last_cmd = t_first - age
            rec = dict(run=Path(d).name, status_index=i,
                       esp_t_first_lost_ms=round(t_first, 1),
                       cmd_age_at_first_lost_ms=age,
                       lower_bound_ms=None if prev is None else round(int(prev["t_us"]) / 1000 - last_cmd, 1),
                       last_ok_cmd_age_ms=None if prev is None else int(prev["cmd_age_ms"]),
                       esp_status_gap_before_ms=None if prev is None else round((int(first["t_us"]) - int(prev["t_us"])) / 1000, 1),
                       laptop_rx_gap_before_ms=None if prev is None else round((int(first["laptop_rx_us"]) - int(prev["laptop_rx_us"])) / 1000, 1),
                       lost_statuses=j - i + 1,
                       lost_duration_esp_ms=round((int(last["t_us"]) - int(first["t_us"])) / 1000, 1),
                       recovered=end is not None,
                       last_cmd_seq_before=None if prev is None else int(prev["last_cmd_seq"]),
                       last_cmd_seq_after=None if end is None else int(end["last_cmd_seq"]))
            recs.append(rec)
    with open(out_csv, "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(recs[0].keys()) if recs else ["run"]); wr.writeheader(); wr.writerows(recs)
    print(json.dumps(recs, indent=1))
    return recs


if __name__ == "__main__":
    main(sys.argv[1:-2], sys.argv[-2], sys.argv[-1])
