"""AP50 per place and class from a YOLO save_json predictions file (CARD val only). Usage: card_ap_by_place.py <pred_dir_name> <split>
category_id in Ultralytics json = class index + 1 for non-COCO data. Image size from the image header."""
import os, sys, json, re, collections
import numpy as np
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PD, SP = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'val'
D = os.path.join(R, 'data', 'road_hazards_card_v4')
pred = collections.defaultdict(list)
for p in json.load(open(os.path.join(R, 'runs', 'detect', PD, 'predictions.json'))):
    x, y, w, h = p['bbox']; pred[p['image_id']].append((p['category_id'] - 1, p['score'], x, y, x + w, y + h))
def place(st):
    ds, seq, fr = st.split('__'); return 'germany' if ds == 'Germany-Batch1' else re.match(r'[a-z]+', seq.lower()).group()
def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); i = ix * iy
    return i / ((a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i + 1e-9)
acc = collections.defaultdict(lambda: [[], [], 0])
for f in sorted(x for x in os.listdir(os.path.join(D, 'images', SP)) if x.endswith('.jpg')):
    st = f[:-4]; W, H = 958, 960  # all CARD frames 2248x2252 resized to longer side 960 (checked on every 200th image)
    gt = []
    for l in open(os.path.join(D, 'labels', SP, st + '.txt')).read().split('\n'):
        v = l.split()
        if len(v) == 5:
            c, cx, cy, w, h = int(v[0]), *map(float, v[1:]); gt.append((c, (cx-w/2)*W, (cy-h/2)*H, (cx+w/2)*W, (cy+h/2)*H))
    for c in (0, 1):
        g = [b[1:] for b in gt if b[0] == c]; used = [False] * len(g)
        ps = sorted([p for p in pred.get(st, []) if p[0] == c], key=lambda p: -p[1])
        for key in ('ALL', place(st)):
            acc[(key, c)][2] += len(g)
        for p in ps:
            best, bj = 0.5, -1
            for j, gb in enumerate(g):
                if not used[j]:
                    o = iou(p[2:], gb)
                    if o >= best: best, bj = o, j
            tp = 1 if bj >= 0 else 0
            if bj >= 0: used[bj] = True
            for key in ('ALL', place(st)):
                acc[(key, c)][0].append(tp); acc[(key, c)][1].append(p[1])
def ap(tp, cf, n):
    if n == 0: return float('nan')
    o = np.argsort(-np.array(cf)); tp = np.array(tp)[o]; c = np.cumsum(tp); fp = np.cumsum(1 - tp)
    r = c / n; pr = c / np.maximum(c + fp, 1e-9)
    mr = np.concatenate(([0.], r, [r[-1] if len(r) else 1.], [1.])); mp = np.concatenate(([1.], pr, [0.], [0.]))
    mp = np.flip(np.maximum.accumulate(np.flip(mp))); x = np.linspace(0, 1, 101); y = np.interp(x, mr, mp)
    return float(((y[1:] + y[:-1]) / 2 * np.diff(x)).sum())
for key in sorted(set(k for k, _ in acc), key=lambda k: (k != 'ALL', k)):
    a0, a1 = acc[(key, 0)], acc[(key, 1)]
    print('%-10s pothole AP50 %.3f (gt %4d) | speed_bump AP50 %.3f (gt %4d)' % (key, ap(*a0), a0[2], ap(*a1), a1[2]))
