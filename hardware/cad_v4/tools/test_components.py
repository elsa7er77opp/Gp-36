import time, sys
sys.path.insert(0, ".")
import components as C
for fn in ["hc_sr04", "gy521", "oled", "lm2596", "esp32_cam", "tf_luna", "devkit", "female_headers_devkit", "perfboard", "l298n", "capacitor_1000uf", "screw_terminal_2p"]:
    t = time.time(); c = getattr(C, fn)()
    bb = c.val().BoundingBox()
    print(f"{fn:22s} {time.time()-t:6.1f}s pieces={list(c.pieces)} bbox x[{bb.xmin:.1f},{bb.xmax:.1f}] y[{bb.ymin:.1f},{bb.ymax:.1f}] z[{bb.zmin:.1f},{bb.zmax:.1f}]", flush=True)
