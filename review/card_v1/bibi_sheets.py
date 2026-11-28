"""Stage 45p: 30 Bibi val frames (different sequences): GT boxes GREEN (G=bump / P=pothole), Run 1 speed_bump predictions RED,
pothole predictions BLUE, each with its confidence; up to 6 predictions per class per frame, confidence >= 0.005 (low ones included)."""
import os, json, csv, random, collections
from PIL import Image, ImageDraw
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); D = os.path.join(R, 'data', 'road_hazards_card_v4'); W, H = 958, 960
pred = collections.defaultdict(list)
for p in json.load(open(os.path.join(R, 'runs', 'detect', 'card_C_11n_960_s0_CARDVAL', 'predictions.json'))):
    if p['score'] >= 0.005: pred[p['image_id']].append(p)
rows = list(csv.DictReader(open(os.path.join(os.path.dirname(__file__), 'bibi_bump_check.csv'))))
imgs = collections.defaultdict(list)
for r in rows:
    if r['image'] not in imgs[r['seq']]: imgs[r['seq']].append(r['image'])
plan = {'bibi_night_7': 12, 'BiBi1_cam1_contaminated': 8, 'BiBi2_cam1_contaminated': 4, 'Bibi1': 3, 'bibi_night_6': 3}
pick = []
for s, n in plan.items():
    L = sorted(imgs[s]); step = max(1, len(L) // n); pick += [(s, x) for x in L[::step][:n]]
for k in range(3):
    sh = Image.new('RGB', (480 * 5, 480 * 2), (0, 0, 0))
    for t, (s, st) in enumerate(pick[k * 10:(k + 1) * 10]):
        im = Image.open(os.path.join(D, 'images', 'val', st + '.jpg')).convert('RGB'); d = ImageDraw.Draw(im)
        for l in open(os.path.join(D, 'labels', 'val', st + '.txt')).read().split('\n'):
            v = l.split()
            if len(v) == 5:
                c, cx, cy, w, h = int(v[0]), *map(float, v[1:])
                d.rectangle([(cx-w/2)*W, (cy-h/2)*H, (cx+w/2)*W, (cy+h/2)*H], outline=(0, 255, 0), width=5)
                d.text(((cx-w/2)*W, (cy-h/2)*H - 14), 'GT ' + ('bump' if c else 'pot'), fill=(0, 255, 0))
        for c, col in ((1, (255, 0, 0)), (0, (0, 128, 255))):
            for p in sorted([p for p in pred[st] if p['category_id'] - 1 == c], key=lambda p: -p['score'])[:6]:
                x, y, w, h = p['bbox']; d.rectangle([x, y, x + w, y + h], outline=col, width=3)
                d.text((x, y + h + 2), '%.3f' % p['score'], fill=col)
        d.text((10, 10), s, fill=(255, 255, 0))
        sh.paste(im.resize((480, 480)), ((t % 5) * 480, (t // 5) * 480))
    sh.save(os.path.join(os.path.dirname(__file__), 'bibi_sheet_%d.jpg' % k), quality=85)
print(len(pick), [s for s, _ in pick])
