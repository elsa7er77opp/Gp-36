"""Stage 45p: every speed_bump GT box of the Bibi val sequences vs Run 1 predictions (all confidences >= 0.001).
Per GT: best IoU with a speed_bump prediction (any conf) and its conf; how many speed_bump predictions lie mostly INSIDE the GT
(>= 70 % of the prediction area inside) and how wide they are relative to the GT (segment-style detection); pothole predictions
on the GT. Read-only. Prints per sequence and writes bibi_bump_check.csv."""
import os, json, csv, collections
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
D = os.path.join(R, 'data', 'road_hazards_card_v4'); W, H = 958, 960
pred = collections.defaultdict(list)
for p in json.load(open(os.path.join(R, 'runs', 'detect', 'card_C_11n_960_s0_CARDVAL', 'predictions.json'))):
    x, y, w, h = p['bbox']; pred[p['image_id']].append((p['category_id'] - 1, p['score'], x, y, x + w, y + h))
def inter(a, b): return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
def area(a): return (a[2] - a[0]) * (a[3] - a[1])
rows = []
for f in sorted(x for x in os.listdir(os.path.join(D, 'labels', 'val')) if '__' in x):
    ds, seq, fr = f[:-4].split('__')
    if 'bibi' not in seq.lower(): continue
    for l in open(os.path.join(D, 'labels', 'val', f)).read().split('\n'):
        v = l.split()
        if len(v) != 5 or v[0] != '1': continue
        cx, cy, w, h = map(float, v[1:]); g = ((cx - w/2)*W, (cy - h/2)*H, (cx + w/2)*W, (cy + h/2)*H)
        best = (0, 0); inside = []; pot = 0
        for c, s, *b in pred.get(f[:-4], []):
            i = inter(b, g); iou = i / (area(b) + area(g) - i + 1e-9)
            if c == 1:
                if iou > best[0]: best = (iou, s)
                if i >= 0.7 * area(b) and s >= 0.05: inside.append(((b[2] - b[0]) / (g[2] - g[0]), s))
            elif c == 0 and iou >= 0.3 and s >= 0.05: pot += 1
        rows.append(dict(seq=seq, image=f[:-4], gt_w_px=round(g[2]-g[0]), gt_h_px=round(g[3]-g[1]), best_iou=round(best[0], 3), best_conf=round(best[1], 4),
                         n_inside_conf05=len(inside), inside_max_width_ratio=round(max([r for r, _ in inside], default=0), 2), pothole_preds_on_gt=pot))
with open(os.path.join(os.path.dirname(__file__), 'bibi_bump_check.csv'), 'w', newline='') as fo:
    w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
by = collections.defaultdict(list)
for r in rows: by[r['seq']].append(r)
print('seq | GT | no pred at all (best IoU<0.1) | IoU 0.1-0.5 | IoU>=0.5 | GT with >=2 inside preds (conf>=.05) | median GT w px')
for s, L in sorted(by.items()):
    n = len(L); a = sum(r['best_iou'] < 0.1 for r in L); b = sum(0.1 <= r['best_iou'] < 0.5 for r in L); c = sum(r['best_iou'] >= 0.5 for r in L)
    seg = sum(r['n_inside_conf05'] >= 2 for r in L); mw = sorted(r['gt_w_px'] for r in L)[n // 2]
    print('%-26s %4d | %4d | %4d | %4d | %4d | %d' % (s, n, a, b, c, seg, mw))
