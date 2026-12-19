# view + screenshot helpers (port of step15 ViewZUp / Shot; SW matrix convention = columns, calibrated in step15.txt)
from swlib import cv, call, putref
import time, math, win32gui, win32con, win32process, psutil
from swlib import W, shot, L
def front_sw():
    """bring SW main window to the front (win32 only; pywinauto is NOT imported here - it breaks the COM proxies of this process)"""
    import win32api
    pids = [q.pid for q in psutil.process_iter(['name']) if (q.info['name'] or '').lower() == 'sldworks.exe']
    hs = []
    def cb(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetParent(h) == 0 and win32process.GetWindowThreadProcessId(h)[1] in pids and 'SOLIDWORKS' in win32gui.GetWindowText(h): hs.append(h)
    win32gui.EnumWindows(cb, None)
    if not hs: W("   SW main window not found"); return False
    h = hs[0]
    for _ in range(3):
        try:
            win32api.keybd_event(0x12, 0, 0, 0); win32api.keybd_event(0x12, 0, 2, 0)   # ALT tap unlocks SetForegroundWindow
            win32gui.ShowWindow(h, win32con.SW_MAXIMIZE); win32gui.SetForegroundWindow(h)
        except Exception as e: W("   foreground err " + str(e)[:80])
        time.sleep(1.5)
        fg = win32gui.GetForegroundWindow()
        if win32process.GetWindowThreadProcessId(fg)[1] in pids: break
    ok = win32process.GetWindowThreadProcessId(fg)[1] in pids
    W(f"   SW foreground={ok} ('{win32gui.GetWindowText(fg)[:60]}')")
    return ok
def view_zup(app, p, d=(1.0, -1.0, 0.8), u=(0.0, 0.0, 1.0)):
    dx, dy, dz = d; n = math.sqrt(dx*dx+dy*dy+dz*dz); dx, dy, dz = dx/n, dy/n, dz/n
    t = u[0]*dx+u[1]*dy+u[2]*dz
    yx, yy, yz = u[0]-t*dx, u[1]-t*dy, u[2]-t*dz; n = math.sqrt(yx*yx+yy*yy+yz*yz); yx, yy, yz = yx/n, yy/n, yz/n
    xx, xy, xz = yy*dz-yz*dy, yz*dx-yx*dz, yx*dy-yy*dx
    a = [xx, yx, dx, xy, yy, dy, xz, yz, dz, 0, 0, 0, 1.0, 0, 0, 0]  # columns convention (step15: rowConv = -1)
    import pythoncom; from win32com.client import VARIANT
    tf = call(cv(app, "GetMathUtility"), "CreateTransform", VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, a))
    p = app.ActiveDoc
    mv = cv(p, 'ActiveView')
    putref(mv, "Orientation3", tf)
    call(mv, "GraphicsRedraw", None)
    W("   view read back: " + " ".join("%.2f" % x for x in cv(cv(mv, "Orientation3"), "ArrayData")[:9]))
    cv(p, "ViewZoomtofit2")
    cv(p, "GraphicsRedraw2")
def mesh_shot(app, p, st, name):
    try:
        front_sw()
        view_zup(app, p)
        time.sleep(2); shot(name)
    except Exception as e: W("   mesh_shot err " + str(e)[:150])
def plot_shot(app, p, res, plot, name):
    try:
        e = L(); pl = call(res, "GetPlot", plot, e)
        if pl is None: W(f"   plot {plot} not found"); return
        cv(pl, "ActivatePlot")
        front_sw(); view_zup(app, p); time.sleep(2.5); shot(name)
    except Exception as e: W("   plot_shot err " + str(e)[:150])
