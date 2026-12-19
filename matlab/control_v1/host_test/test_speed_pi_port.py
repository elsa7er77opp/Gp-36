"""Host test for hardware/firmware/esp32_devkit_hub/speed_pi.h (P7) - step-by-step agreement with MATLAB pi_step.m.

No host C/C++ compiler is installed on this laptop (only the ESP32 cross-compilers, which cannot run code here), so:
  1. speed_pi.h is COMPILED for the ESP32 with -Wall -Wextra -Werror (speed_pi_compile_check*.c/cpp, compile only);
  2. this test runs a line-by-line Python port of speed_pi_step in float32 (ESP32 float) on the MATLAB test vector
     (results/p4_pi_test_vector.csv: r, y, u_matlab, I_matlab; gains in results/p4_pi_gains.txt) and compares;
  3. the C function body is read and checked to contain the same statements as the port (guards against drift).
Backup path for a real host run: install MSVC Build Tools or MinGW-w64 (needs Ahmed's OK) and compile
speed_pi_compile_check.cpp with a main() that reads the CSV.
Run:  venv\\Scripts\\python matlab\\control_v1\\host_test\\test_speed_pi_port.py
"""
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
f32 = np.float32


def speed_pi_step(st, r, y):
    """Port of speed_pi_step (speed_pi.h), every operation in float32."""
    e = f32(r) - f32(y)
    ic = f32(st["integ"] + f32(st["ki"] * st["ts"]) * e)
    u = f32(st["kp"] * e + ic)
    if u > st["umax"]:
        u = st["umax"]
        if e > 0:
            ic = st["integ"]
    elif u < st["umin"]:
        u = st["umin"]
        if e < 0:
            ic = st["integ"]
    st["integ"] = ic
    return u


def check_c_body():
    h = (ROOT / "hardware/firmware/esp32_devkit_hub/speed_pi.h").read_text(encoding="utf-8")
    body = re.search(r"static inline float speed_pi_step\(.*?\n}\n", h, re.S).group(0)
    need = ["const float e = r - y;", "float ic = c->integ + c->ki * c->ts * e;", "float u = c->kp * e + ic;",
            "if (u > c->umax) {", "u = c->umax;", "if (e > 0.0f) ic = c->integ;", "} else if (u < c->umin) {",
            "u = c->umin;", "if (e < 0.0f) ic = c->integ;", "c->integ = ic;", "return u;"]
    missing = [s for s in need if s not in body]
    return missing


def main():
    v = np.loadtxt(ROOT / "matlab/control_v1/results/p4_pi_test_vector.csv", delimiter=",")
    kp, ki, ts, umin, umax = np.loadtxt(ROOT / "matlab/control_v1/results/p4_pi_gains.txt")
    st = {"kp": f32(kp), "ki": f32(ki), "ts": f32(ts), "umin": f32(umin), "umax": f32(umax), "integ": f32(0)}
    u_port, i_port = [], []
    for r, y in v[:, :2]:
        u_port.append(float(speed_pi_step(st, r, y)))
        i_port.append(float(st["integ"]))
    du = np.abs(np.array(u_port) - v[:, 2])
    di = np.abs(np.array(i_port) - v[:, 3])
    sat = int(np.sum(np.isclose(v[:, 2], umax)) + np.sum(np.isclose(v[:, 2], umin)))
    missing = check_c_body()
    ok = du.max() < 1e-5 and di.max() < 1e-5 and not missing
    print(f"steps {len(v)}, saturated steps in MATLAB vector {sat}")
    print(f"max |u_port - u_matlab| = {du.max():.3e}, max |I_port - I_matlab| = {di.max():.3e} (tolerance 1e-5, float32 vs double)")
    print(f"C body statements missing from speed_pi.h: {missing or 'none'}")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
