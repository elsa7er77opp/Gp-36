# watchdog: python watch.py <timeout_s> <label> <script.py> args...  Runs the child, answers SW dialogs, kills SW on timeout.
import sys, time, subprocess, psutil
from swlib import W, status
from dlg import dialogs, info, press
def _safe_press(w, b):
    try: return press(w, b)
    except Exception: return False
tmo = float(sys.argv[1]); label = sys.argv[2]; cmd = [sys.executable] + sys.argv[3:]
W(f"watch start {label}: timeout {tmo:.0f} s, cmd {' '.join(sys.argv[3:])}")
p = subprocess.Popen(cmd); t0 = time.time(); seen=set()
while p.poll() is None:
    time.sleep(2)
    try: dl = dialogs()
    except Exception: dl = []
    for w in dl:
        try:
            title, txt, btns = info(w)
        except Exception: continue
        key = (title, txt)
        if key not in seen: W(f"   dialog seen: '{title}' text='{txt[:300]}' buttons={btns}"); seen.add(key)
        low = (title+" "+txt).lower()
        if any(k in low for k in ("remesh", "delete the result", "results will be deleted", "re-mesh", "mesh will be deleted", "delete existing")):
            for b in ("OK","Yes"):
                if b in btns and _safe_press(w, b): W(f"   pressed {b} on '{title}'"); break
    if time.time() - t0 > tmo:
        W(f"   TIMEOUT {label} after {time.time()-t0:.0f} s -> killing child and SLDWORKS.exe")
        p.kill()
        for q in psutil.process_iter(['name']):
            if (q.info['name'] or '').lower()=='sldworks.exe': q.kill()
        status(label, f"HUNG > {tmo:.0f} s, child + SolidWorks killed", "restart SW, retry / fallback")
        sys.exit(9)
W(f"watch end {label}: rc={p.returncode}, {time.time()-t0:.0f} s"); sys.exit(p.returncode)
