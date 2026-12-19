# Inside the Simulink blocks - GP36 control model (draft for the meeting 15/12/2026)

Models: matlab/control_v1/gp36_plant.slx and gp36_supervisor.slx (MATLAB R2024b). All results are simulated.
Values from matlab/control_v1/params.m ('small' car set); derived numbers calculated by me from those values.

## Model 1 - gp36_plant.slx (the car alone)
| Block | Type | What is inside | Meaning |
|---|---|---|---|
| duty | Step | value duty0, then duty1 at time t_sw | PWM duty sent to the motor driver (0 to 0.78 = 200/255) |
| mode | Step | 0, then mode1 at t_sw | 0 = drive, 1 = coast (driver off), 2 = short brake |
| Vbat | Constant | Vb = 7.4 V | 2S battery voltage (nominal) |
| grade | Constant | 0 | road slope (0 = flat) |
| plant | MATLAB Function | one line: dx = gp36_deriv(x, duty, mode, Vbat, grade, p) | the car physics; equations below |
| x | Integrator 1/s | integrates dx, start value x0 | gives the 3 states: i (A), v (m/s), s (m) |
| dmx | Demux | splits x into i, v, s | |
| encoder | Fcn | floor(s / (2*pi*rw/N)) | counts of a 20-slot wheel encoder (10.2 mm per count) |
| log_x, log_cnt | To Workspace | | saves results for the plots |
| t1, t2 | Terminator | | unused outputs (i, v) closed |

### Inside "plant" (gp36_deriv.m) - three equations
1. Battery + L298N: Vterm = Vbat - Rbatt*n*|i|*|duty| ; Vm = duty * max(Vterm - 1.8, 0)
2. DC motor current (per motor): L di/dt = Vm - R*i - k*w (drive) ; = -(R+Rsw)*i - k*w (short brake) ; coast: i falls to 0 in about 1 ms
   w = v / rw (wheel speed).
3. Car speed: m_eq dv/dt = Ftrac - Fg - Frr*sign(v) ; ds/dt = v
   Fm = n*k*i/rw (motor force at the wheels), Ftrac = Fm - Fdrv*sign(v) limited to +-mu*m*g (tyre grip),
   if the car is (almost) stopped and the force is smaller than Fdrv + Frr, it stays stopped (static friction).

| Symbol | Value | Source |
|---|---|---|
| n | 4 motors | outline (4WD lab car) |
| R | 4.0 ohm | 6 V / 1.5 A stall (Adafruit 3777 TT motor) |
| k | 0.205 V.s/rad | calculated from 6 V, 250 rpm, 0.16 A no-load |
| L | 2 mH | assumed |
| rw | 32.5 mm | assumed (65 mm wheel) |
| m | 1.602 kg | car 1.0 kg assumed + pod 0.602 kg (CAD) |
| m_eq | 1.682 kg | m * 1.05 (wheel inertia, assumed) |
| Fdrv | 4.03 N | n*Tf/rw, gearbox friction (calculated) |
| Frr | 1.10 N | Crr*m*g, Crr = 0.07 (rubber on concrete) |
| mu*m*g | 9.43 N | mu = 0.6 (rubber on dry concrete, low end) |
| Vdrop | 1.8 V | ST L298 datasheet at 1 A |
| Rbatt | 0.2 ohm | 2 x 0.1 ohm (Samsung 18650 spec) |

## Model 2 - gp36_supervisor.slx (obstacle stop: sensor -> laptop -> ESP32 -> car)
| Block | Type | What is inside | Meaning |
|---|---|---|---|
| range | Fcn | 2.6 - u(1) | distance to an obstacle 2.6 m ahead (u = distance driven) |
| fsm | Stateflow chart | 3 states SAFE / WARNING / STOP (figure) | laptop decision: r < 2 m WARNING, r < 0.5 m STOP, back to SAFE if r >= 2 m |
| latency | Transport Delay | 0.3 s | Wi-Fi + processing delay before the ESP32 gets the state |
| hub | MATLAB Function | 5 lines (below) | ESP32 DevKit: state -> duty and mode |
| Vbat | Constant | 7.4 V | battery |
| plant, x, dmx | same as model 1 | | the car |
| lst, lx | To Workspace | | saves state and x |

### Inside "hub" (feed-forward, no feedback)
- vref = 0.40 m/s in SAFE, 0.20 m/s in WARNING.
- current needed to beat friction: i = (Fdrv + Frr)*rw/(n*k) = 0.204 A (calculated)
- voltage needed: Vm = R*i + k*vref/rw -> duty = Vm / (Vbat - 1.8): 0.595 at 0.40 m/s, 0.370 at 0.20 m/s (calculated)
- STOP: duty = 0 and mode = 2 (short brake).
- Note: the firmware has a speed PI (speed_pi.h, same as pi_step.m, Kp 0.0698, Ki 6.976); it is NOT inside this Simulink model.

### Result of this model (simulated, p5_scenarios.json)
Start at 0.40 m/s, obstacle at 2.6 m, 0.3 s latency, short brake: the car stops 0.43 m before the obstacle.
