# list / auto-answer top-level dialogs of SLDWORKS.exe
import sys, psutil
from pywinauto import Desktop
def sw_pids():
    return [p.pid for p in psutil.process_iter(['name']) if (p.info['name'] or '').lower()=='sldworks.exe']
def dialogs():
    pids = sw_pids(); out=[]
    for w in Desktop(backend='win32').windows():
        try:
            if w.process_id() in pids and w.is_visible() and w.class_name()=='#32770': out.append(w)
        except Exception: pass
    return out
def info(w):
    btns=[]; txt=[]
    try:
        for c in w.descendants():
            fc=c.friendly_class_name()
            if fc=='Button' and c.is_visible(): btns.append(c.window_text().replace('&',''))
            elif fc=='Static' and c.window_text().strip(): txt.append(c.window_text().strip())
    except Exception: pass
    return w.window_text(), " | ".join(txt), btns
def press(w, label):
    for c in w.descendants():
        if c.friendly_class_name()=='Button' and c.is_visible() and c.window_text().replace('&','').strip().lower()==label.lower():
            c.click(); return True
    return False
if __name__=='__main__':
    for w in dialogs(): print(info(w))
