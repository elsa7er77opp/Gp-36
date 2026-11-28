# P2.2 - `ClockSync.esp_to_laptop_us` latent issue (2026-11-22, Claude Code)

## Where it is used
- Defined in `hardware/laptop/hub_link.py` (class `ClockSync`, method `esp_to_laptop_us`).
- Callers: **none** in the project code (`grep esp_to_laptop_us` over `*.py`, venv excluded). A copy exists in
  `PROJECT_FILES/05_Code_key_files/hub_link.py` (a document copy, not run, not changed).
- So today no live path is affected. It matters as soon as fusion converts ESP sensor timestamps
  (`t_us` in `S` status packets and in each `I` IMU sample) to laptop time.

## The problem
- The ESP32 `micros()` is a 32-bit counter (`uint32_t` in `hardware/firmware/esp32_devkit_hub/esp32_devkit_hub.ino`
  and `esp32_link_demo.ino`); it wraps every 2^32 us (about 71.6 min).
- `ClockSync.add()` **unwraps** the ping times (`rx`, `tx`) before computing `offset_us`, so the offset is
  on the unwrapped ESP timeline.
- `esp_to_laptop_us(esp_us)` subtracted that offset from a **raw** (wrapped) ESP time. After the first wrap
  the result is wrong by `wraps x 2^32` us.
- Calling `unwrap()` on sensor timestamps would not be a correct fix either: `unwrap()` changes the shared
  wrap state and assumes calls arrive in time order, and status/IMU times interleave with ping times.

## Reproduction (before the fix, simulated clocks, no hardware)
Laptop clock near 2^32, ESP clock = laptop + 1,000,000 us (mod 2^32), 6 pings across one wrap, then one
data timestamp 50 ms after the last ping:
`offset_us 1000000, wraps 1; true laptop 4297017296, got 2050000, error -4294967296` (= -2^32).

## Fix (no protocol change, FSM unchanged, firmware unchanged)
- New `ClockSync.to_unwrapped(esp_us)`: maps a raw 32-bit ESP time to the unwrapped timeline by choosing the
  multiple of 2^32 nearest the latest ping reply. It does not change the wrap state and works for readings
  just before or just after a wrap.
- `esp_to_laptop_us` now uses it. Returns `None` before the first ping reply (as before when no offset).
- Limit (documented in the code): correct only while the reading is within +-2^31 us (about 35.8 min) of the
  latest ping reply. HubLink pings continuously, so this holds while the link is up; if pings stop for longer,
  the conversion can be off by 2^32 and fusion must treat the reading as stale anyway.

## Tests
`hardware/tests/test_hub_link.py`, new tests in `TestClockSync` (simulated clocks only - not hardware evidence):
- conversion across one and two wraps, readings before and after the wrap, and `None` before sync.
Run output: `review/stage61/tests_2026-11-22.txt`.

## Fallback
If Ahmed prefers no change in `hub_link.py`, revert to the old method body (2 lines, shown in the PROJECT_LOG
entry) and require fusion code to call `to_unwrapped` itself; or extend the firmware to send a 64-bit
`esp_timer_get_time()` (that one would be a protocol change and needs approval).
