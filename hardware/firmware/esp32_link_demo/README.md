# esp32_link_demo - first hardware loop (LED only, no motors)

Board for now: own NodeMCU ESP-32S (38 pins), temporary until the requested DevKit V1 arrives. Nothing else is wired.

1. Arduino IDE -> Boards Manager -> install "esp32 by Espressif Systems".
2. Copy `secrets_example.h` to `secrets.h` (same folder). Put the Wi-Fi name/password the laptop is on (or the laptop hotspot)
   and `LAPTOP_IP` = the laptop IPv4 from `ipconfig` on that network.
3. Tools -> Board -> "NodeMCU-32S"; Port -> the board COM port. Verify, then Upload (hold BOOT if upload waits at "Connecting...").
4. Serial Monitor 115200 -> note the IP the ESP32 prints.
5. Run `bat\run_esp_I_link_demo_visible.bat`, type that IP.

LED (GPIO2): solid = STOP / link lost; slow blink = SAFE; fast blink = WARNING.
If the board has no LED on GPIO2: external LED + 220 ohm from GPIO2 to GND.
If no status arrives: same network? Windows firewall allowing python on UDP 5006? LAPTOP_IP correct?

Software-only check (no board): `python tools/test_demo_fsm_to_esp.py` (emulated ESP on 127.0.0.1). Its timings are loopback only,
NOT a hardware result.
