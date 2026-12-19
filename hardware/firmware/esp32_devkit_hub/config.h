// config.h - GP36 ESP32 DevKit sensor hub: pins and limits.
// Board (ordered, items sheet 29 Oct 2026): ESP32 DevKit V1, 30-pin, ESP32-WROOM-32, CP2102.
// The DELIVERED board is not yet confirmed. Check every pin against the real board before wiring.
// PROVISIONAL pin map: based on the 24 Oct draft (claude/05-components-and-bom.md, section 4),
// with these changes (see hardware/docs/DEVKIT_SETUP.md):
//   - left HC-SR04 TRIG moved 5 -> 23 (GPIO5 is a strapping pin);
//   - right HC-SR04 added on TRIG 4 / ECHO 19 (second sensor added on 29 Oct).
#pragma once

// ---- Mode -------------------------------------------------------------------
// 0 = normal hub. 1..6 = bench test of one part only (see DEVKIT_SETUP.md).
// Mode 6 (motors) needs the wheels OFF the ground and Ahmed's explicit approval.
#ifndef TEST_MODE
#define TEST_MODE 0
#endif

// ---- Pins (PROVISIONAL) -------------------------------------------------------
#define PIN_LUNA_RX      16   // ESP32 RX2  <- TF-Luna TX (3.3 V UART)
#define PIN_LUNA_TX      17   // ESP32 TX2  -> TF-Luna RX
#define PIN_I2C_SDA      21   // MPU6050 x2 (0x68, 0x69) + OLED SSD1306 (0x3C)
#define PIN_I2C_SCL      22
#define PIN_US_L_TRIG    23   // HC-SR04 left  TRIG (3.3 V output is enough to trigger)
#define PIN_US_L_ECHO    18   // HC-SR04 left  ECHO through 1k/2k divider (5 V -> 3.3 V)
#define PIN_US_R_TRIG     4   // HC-SR04 right TRIG
#define PIN_US_R_ECHO    19   // HC-SR04 right ECHO through 1k/2k divider
#define PIN_MOT_ENA      25   // L298N ENA (PWM, left side)
#define PIN_MOT_IN1      26
#define PIN_MOT_IN2      27
#define PIN_MOT_ENB      14   // L298N ENB (PWM, right side)
#define PIN_MOT_IN3      32
#define PIN_MOT_IN4      33
#define PIN_ENC_L        34   // LM393 left  (input only; module has its own pull-up)
#define PIN_ENC_R        35   // LM393 right
#define PIN_VBAT         36   // ADC1 (works with Wi-Fi). Divider 10k (top) / 4.7k (bottom)
#define PIN_STATUS_LED    2   // on-board LED of DevKit V1 (blinks = link OK, solid = STOP)

// ---- I2C addresses ------------------------------------------------------------
#define MPU_LEFT_ADDR    0x68 // AD0 -> GND
#define MPU_RIGHT_ADDR   0x69 // AD0 -> 3.3 V
#define OLED_ADDR        0x3C

// ---- Network ------------------------------------------------------------------
// Wi-Fi name/password and laptop IP go in secrets.h (copy secrets_example.h). Never commit secrets.h.
#define UDP_CMD_PORT     5005 // laptop -> ESP32 commands / pings
#define UDP_DATA_PORT    5006 // ESP32 -> laptop sensor and IMU packets

// ---- Timing -------------------------------------------------------------------
#define STATUS_PERIOD_MS   20   // status packet 50 Hz
#define IMU_PERIOD_US    5000   // IMU sampling 200 Hz (both IMUs)
#define IMU_BATCH           10  // samples per IMU packet (= 20 packets/s at 200 Hz; keeps each UDP packet < 1 KB)
#define US_PERIOD_MS        30  // ultrasonic: left and right alternate every 30 ms (no cross-talk)
#define US_TIMEOUT_US    25000  // ~4.3 m round trip limit
#define OLED_PERIOD_MS     250  // 4 Hz (18/12, was 500 = 2 Hz, looked laggy): each refresh blocks the shared I2C bus ~25 ms

// ---- Fail-safe (A5: STOP within <= 1 s when link or required data is lost) ------
// These are the hub's own limits; the laptop FSM keeps its own decision thresholds.
#define CMD_TIMEOUT_MS     300  // no valid DRIVE command for 300 ms -> STOP
#define LUNA_TIMEOUT_MS    300  // no valid TF-Luna frame for 300 ms -> STOP
#define LOCAL_STOP_CM       50  // local reflex: STOP if TF-Luna or ultrasonic < 50 cm while driving
                                // (same value as range_stop_m 0.5 in perception configs / PDS R7)
#define MAX_PWM            200  // 0..255 cap for bench work; change only with approval

// ---- Stop = active short brake (2026-11-27, owner approval in PROMPT_FIRMWARE_BRAKE_PI.md) ---------------------
// Every stop reason: EN = BRAKE_PWM duty, IN1 = IN2 = LOW (L298 "fast motor stop"). Before init: EN low (coast).
// Calculated brake current at 0.5 m/s with the ASSUMED TT motors (2 per channel): 1.26-1.57 A per channel, inside the
// L298 2 A DC limit (review/stage67/FIRMWARE_BRAKE_PI.md). 255 = full brake. If system ID measures a lower motor
// resistance (channel brake current > 2 A), use the backup in that report (BRAKE_PWM < 255 or coast first).
#define BRAKE_PWM          255

// ---- Closed-loop wheel speed (speed_pi.h; gains from matlab/control_v1/results/p4_pi_design.json, ASSUMED plant) --
#define PI_PERIOD_MS        20  // Ts
#define PI_KP          0.06976f
#define PI_KI           6.976f
#define WHEEL_RADIUS_M  0.0325f // ASSUMED 65 mm TT wheel (matlab params.m); re-check on the car
#define ENC_SLOTS           20  // ASSUMED 20-slot disc (matlab params.m); one RISING edge per slot
#define ENC_TIMEOUT_US  200000  // no edge for 200 ms -> measured speed 0

// ---- Battery ------------------------------------------------------------------
#define VBAT_DIVIDER     ((30.0f + 7.5f) / 7.5f)   // 18/12: "Voltage Sensor <25V" module, 30k (3002) / 7.5k (7501); was 10k / 4.7k
#define VBAT_CAL         1.118f   // 18/12 20:52: multimeter 7.94 V / OLED 7.1 V (OLED rounded to 0.1 V -> 1.110-1.126)
