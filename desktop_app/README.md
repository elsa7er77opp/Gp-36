# GP36 Station - quick start (one page)

A native Windows program for the GP36 pod: camera + AI detection, sensors, recording, replay and evidence.
Nothing in it has been tried with the real boards yet (see REPORT.md).

## 1. Start
- First time only: double-click **`Create shortcut.bat`** (in this folder). It puts "GP36 Station" on the Desktop and
  in the Start menu, plus "GP36 Station (demo)" on the Desktop. No admin rights needed.
- Open **GP36 Station** (real sources) or **GP36 Station (demo)** (everything simulated, marked SIMULATED on screen,
  in recordings, exports and PDFs).
- The program finds the `GP36_AI` folder by itself. If it cannot, it asks once and remembers it.
- The AI worker runs in the project's main `venv` (torch stays there). Its state is in the top bar and in
  System > Health. "Restart worker" is there and on the Live page.
- It always starts in **STOP**. **Space** or the STOP button latches STOP from every screen. RESUME = two steps
  (press RESUME, then confirm within 5 s). Lost data, a lost link or a dead worker latch STOP by themselves.
- Keys: Ctrl+1..7 pages, Ctrl+K command palette, F11 presentation mode, Ctrl+R record, Ctrl+Shift+R resume,
  Ctrl+T theme.

## 2. Connect the camera
Camera page (Ctrl+3): pick or type the camera address (192.168.4.1 = the camera's own network GP36-CAM,
172.20.10.2 = phone hotspot) and press **Connect**. The picture, frame rate, size and age appear. The delay wizard on the same page measures
camera-to-screen delay with a phone stopwatch.

## 3. Connect the sensors
System page (Ctrl+7) > Connect: pick the COM port of the sensor board (Refresh lists the ports) and press
**Connect**; type the hub IP for the hub link. **The program opens a port only when you press Connect.**
Every value shows its source and age; old values dim, missing values show "-".
With a real hub, DRIVE / SPEED stay locked: "Locked - needs Ahmed's approval on the bench".

**New 2026-12-18 (bench hub over Wi-Fi):**
- System > Connect > **Connect camera + hub**: one press, last addresses used (first time: camera 172.20.10.2, hub 172.20.10.4). Wi-Fi only, no COM port.
- Battery (top bar, Live page, Sensors page): volts + percent, the same 2S table as the hub OLED, marked approx.; "-" = no hub or switch OFF (< 5.5 V); LOW below 20 %, VERY LOW below 10 % (display only, no automatic STOP).
- Hub state in words wherever it is shown, e.g. "STOP: laptop STOP / no DRIVE, TF-Luna not connected" (hub reason bits 0x01-0x10).
- Each hub IMU shows MISSING with the time it went missing (Sensors page); every MISSING / back goes into the event log and the recording.
- `--demo` now shows these too (SIMULATED): battery 8.4 -> 6.6 V over 5 min, TF-Luna on/off, left IMU missing 4 s in every 30 s.

## 4. Tape check (HC-SR04, limit A4: absolute error <= 6 cm)
Tests page (Ctrl+4) > Tape > **Start**: put a flat target at 20 cm, press **Sample 5 s**, repeat at 50 cm and
100 cm, then **Save CSV + plot + PDF**. Files go to `station_data/tests/` with mean, spread and error per distance.
The MPU zero / tilt and encoder-count tests work the same way.

## 5. Record
Press **Record** in the top bar (or Ctrl+R), press again to stop. A session = picture (MJPEG), decisions,
detections, telemetry and events, in `station_data/sessions/<date-time>/`. Recording stops by itself when the disk
has less than 15 GB free. A recording cut by a crash is recovered at the next start.

## 6. Replay
Sessions page (Ctrl+5): pick a session, use the timeline, play / pause; Left / Right arrow or "-1 / +1 frame".
Picture, boxes and plots stay in step. Export MP4, CSV or PDF from the same page (marked REPLAY / SIMULATED when
that applies).

Files: everything this program writes stays in `desktop_app/station_data/`. Rebuild the exe: `build_exe.bat`.
