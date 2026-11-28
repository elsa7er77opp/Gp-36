# P3.1 - LINK_LOST timing in the Stage 60 demo logs + software fault injection (2026-11-22, Claude Code)

**All results here: simulation / log analysis, not a physical pass.** LED-only board, no motors, no vehicle.
A5 (STOP within 1 s on loss, PROJECT_PLAN.md) needs vehicle fault-injection with an agreed timing definition.

## 1. Existing demo logs (read-only)
Script: `tools/stage61_linklost_analysis.py`. Output: `review/stage61/link_lost_episodes.csv`.
Input: `runs/demo_esp/esp_link_20261121-204656/esp_status.csv`, `runs/demo_esp/esp_link_20261121-204912/esp_status.csv`.
Method: ESP clock only (status `t_us`, `cmd_age_ms` = ESP millis() since the last command it received; firmware
`hardware/firmware/esp32_link_demo/esp32_link_demo.ino`, `CMD_TIMEOUT_MS 300`, status every 20 ms).

| Run | Episode | cmd_age at first LINK_LOST status | cmd_age at last OK status | LINK_LOST duration (ESP) | Recovered |
|---|---|---|---|---|---|
| -204656 | none | - | - | - | - |
| -204912 | 1 | 313 ms | 293 ms | 1840 ms (93 statuses) | yes |
| -204912 | 2 | 310 ms | 290 ms | 1880 ms (95 statuses) | yes |

Reading: the time from the last command the ESP received to its own LINK_LOST STOP was between 290-293 ms
(lower bound) and 310-313 ms (upper bound) in both episodes, i.e. the 300 ms timeout plus <= 20 ms status
granularity. This is the ESP-side decision time only. Not measured: time from the last command the laptop
*sent* (laptop send times are not logged), LED or motor response, vehicle stopping.
Note: the laptop receive-time gap between the last OK status and the first LINK_LOST status was 0.0 / 0.2 ms,
so those statuses arrived in a burst after the link came back (buffered); the laptop cannot see a LINK_LOST
while the link is down.

## 2. Software fault-injection tests (new)
File: `hardware/tests/test_fault_injection.py` (8 tests), against the existing simulator `hardware/laptop/hub_sim.py`
over 127.0.0.1. Run output with the printed times: `review/stage61/tests_2026-11-22.txt`.

| Fault | What is injected | Result (one run, simulation) |
|---|---|---|
| Link loss | laptop heartbeat thread stopped | sim LINK_LOST STOP after 312.0 ms (test limit 1000 ms) |
| Sensor loss | range reading set to -1 while driving | sim LUNA_STALE STOP after 31.0 ms |
| Sensor loss (rule) | stale > 300 ms, invalid, never received | STOP in each case (deterministic `decide()` checks) |
| Stream loss | frames stop, loop alive, FSM `tick()` -> STOP -> heartbeat STOP | sim motors 0 after 1032.0 ms (final run); 1031-1078 ms in 5 repeat runs |
| Stream frozen | capture loop blocked (no `tick()`), heartbeat keeps DRIVE | still DRIVE after 1500 ms (known gap) |

Times are from the final run in `review/stage61/tests_2026-11-22.txt` on this laptop and vary run to run.
Correction: the first full run (`tests_2026-11-22_run1_flaky.txt`) measured stream loss from a point after the last
frame (1000.0 ms, assertion failed; an earlier single run said 1015.0 ms). The test now measures from the last frame's
own time stamp; repeat values above are from that fixed version.

## 3. Findings that need Ahmed (no change made)
1. **Stream loss cannot meet 1 s end-to-end with `stale_timeout_s: 1.0`.** The FSM waits > 1.0 s before
   STOP (all four configs in `perception/*.yaml`), then the heartbeat and link add time (1015 ms in the sim).
   Changing the threshold is a threshold change -> owner decision. Options: (a) `stale_timeout_s` 0.5 s;
   (b) keep 1.0 s and define A5 timing from the moment the stream is declared lost (needs supervisor agreement);
   (c) both. Recommendation: (a), because it keeps margin under 1 s with the 300 ms hub timeout.
2. **Frozen capture loop keeps DRIVE (known finding 2 in PROJECT_STATE).** If `cap.read()` blocks, nothing calls
   `tick()` and the HubLink heartbeat repeats the last DRIVE, so the hub never sees LINK_LOST. Fix options
   (code in `tools/demo_fsm_to_esp.py` / `detect_stream.py`, not the FSM): (a) heartbeat sends DRIVE only if the
   caller refreshed the command within N ms (command lease), else STOP; (b) separate watchdog thread calling
   `fsm.tick()`. Recommendation: (a) in `hub_link.py`, because it covers every caller. Needs a go-ahead
   (it changes live-loop behaviour; the protocol stays the same).
3. Laptop send times of commands are not logged, so "last command sent -> STOP" cannot be measured from
   the existing logs. Fallback: add a send-time log column to HubLink in the next demo run (software only).
