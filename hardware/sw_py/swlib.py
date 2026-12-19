# GP36 FEA autorun helpers (Claude Code, 2026-12-07/08). Python port of step15 logic (hardware/sw_macros/step15_mesh_convergence.bas).
import os, time, datetime, subprocess, pythoncom, win32com.client
from win32com.client import VARIANT
ROOT = r"C:\Users\ahmed\Desktop\GP36_AI"
FEA = ROOT + r"\hardware\fea_v1"
STATUS = FEA + r"\AUTORUN_STATUS.md"
LOG = FEA + r"\autorun_sw.txt"
CSV_MC = FEA + r"\mesh_convergence.csv"
SHOT = ROOT + r"\hardware\sw_macros\fullscreen_shot.ps1"
MCAP, MCAM, MLUN = 0.0161, 0.0222, 0.0203

def now(): return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def W(s):
    with open(LOG, "a", encoding="utf-8") as f: f.write(now() + "  " + s + "\n")
    print(s, flush=True)
def status(step, result, nxt):
    with open(STATUS, "a", encoding="utf-8") as f:
        f.write(f"| {now()} | {step} | {result} | {nxt} |\n")
def L(): return VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
def DArr(objs): return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_VARIANT, list(objs))
NOTHING = VARIANT(pythoncom.VT_DISPATCH, None)

def sw():
    pythoncom.CoInitialize()
    return win32com.client.GetActiveObject("SldWorks.Application")

def open_part(app, name):
    e, w = L(), L()
    d = app.OpenDoc6(FEA + "\\" + name, 1, 1, "", e, w)
    a = L()
    app.ActivateDoc3(cv(d, "GetTitle"), False, 0, a)
    time.sleep(2)
    p = app.ActiveDoc
    W(f"   open {name}: title {cv(p, "GetTitle")} e={e.value} w={w.value}")
    return p

def get_study(app, nm):
    cw = app.GetAddInObject("SldWorks.Simulation").CosmosWorks
    sm = cw.ActiveDoc.StudyManager
    for i in range(sm.StudyCount):
        s = sm.GetStudy(i)
        if s.Name == nm:
            sm.ActiveStudy = i
            return sm.GetStudy(i)
    return None

def loads(st):
    lr = st.LoadsAndRestraintsManager
    out = []
    for i in range(lr.Count):
        ec = L()
        out.append(lr.GetLoadsAndRestraints(i, ec))
    return out

def shot(name):
    out = FEA + r"\screens" + "\\" + name + ".png"
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", SHOT, "-out", out], check=False)
    W("   screenshot " + out)
    return out
def cv(o, name):
    """call a zero-arg COM member by DISPID (pywin32 dynamic dispatch mixes up properties and methods)"""
    ole = o._oleobj_
    dispid = ole.GetIDsOfNames(name)
    r = ole.Invoke(dispid, 0, pythoncom.DISPATCH_METHOD | pythoncom.DISPATCH_PROPERTYGET, True)
    if isinstance(r, pythoncom.TypeIIDs.get(pythoncom.IID_IDispatch, type(None))) or type(r).__name__ == 'PyIDispatch':
        return win32com.client.Dispatch(r)
    if isinstance(r, tuple):
        return tuple(win32com.client.Dispatch(x) if type(x).__name__ == 'PyIDispatch' else x for x in r)
    return r
def call(o, name, *args):
    """call a COM method by DISPID with DISPATCH_METHOD only"""
    ole = o._oleobj_; d = ole.GetIDsOfNames(name)
    r = ole.Invoke(d, 0, pythoncom.DISPATCH_METHOD, True, *args)
    return win32com.client.Dispatch(r) if type(r).__name__ == 'PyIDispatch' else r
def putref(o, name, val):
    ole = o._oleobj_; d = ole.GetIDsOfNames(name)
    try: ole.Invoke(d, 0, pythoncom.DISPATCH_PROPERTYPUTREF, False, val._oleobj_)
    except Exception: ole.Invoke(d, 0, pythoncom.DISPATCH_PROPERTYPUT, False, val._oleobj_)
