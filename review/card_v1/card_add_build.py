"""Stage 45q: targeted extra TRAINING examples (nothing from CARD val/test), output road_hazards_card_add:
- pol_v2 TRAIN split (parts_r3/pol_v2, Roboflow 'polisi tidur', human labels): 375 images, modular yellow-black bump segments
  labelled as ONE box per row (= the CARD rule seen on bibi_night_7 val; checked by eye on redpol_look.jpg).
- bucko TRAIN split (parts_r3/bucko, Bucko et al. 2022 dashcam, human labels): 282 images (357 potholes, 103 negatives),
  car view, clear/rain/night/sunset, for potholes found only at low confidence in Bibi/Monte.
Images resized to longer side 960 (same rule as CARD v4, uniform scale -> YOLO boxes unchanged); labels copied as they are
(parts_r3 already uses 0 pothole / 1 speed_bump). Name prefix 'add_' so this folder sorts before road_hazards_card_v4 and
YOLO writes its label cache here, not in v4. Never overwrites."""
import os, csv, shutil, json, collections
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'data', 'road_hazards_card_add'); P = os.path.join(ROOT, 'data', 'old_track', 'parts_r3')
cnt = collections.Counter()
for part in ('pol_v2', 'bucko'):
    for r in csv.DictReader(open(os.path.join(P, part, 'manifest.csv'), encoding='utf-8')):
        if r['split'] != 'train': continue
        src = os.path.join(P, part, r['out_image'].replace('/', os.sep))
        lab = src.replace(os.sep + 'images' + os.sep, os.sep + 'labels' + os.sep).rsplit('.', 1)[0] + '.txt'
        name = 'add_%s__%s' % (part, os.path.basename(src).rsplit('.', 1)[0])
        di, dl = os.path.join(OUT, 'images', 'train', name + '.jpg'), os.path.join(OUT, 'labels', 'train', name + '.txt')
        os.makedirs(os.path.dirname(di), exist_ok=True); os.makedirs(os.path.dirname(dl), exist_ok=True)
        if not os.path.exists(di):
            im = Image.open(src).convert('RGB'); W, H = im.size; s = 960 / max(W, H)
            im.resize((round(W * s), round(H * s)), Image.LANCZOS).save(di, quality=95)
        txt = open(lab).read() if os.path.exists(lab) else ''
        for l in txt.split('\n'):
            v = l.split()
            if v: assert v[0] in ('0', '1') and len(v) == 5, (lab, l); cnt['%s_%s' % (part, v[0])] += 1
        if not os.path.exists(dl): open(dl, 'w', newline='\n').write(txt)
        cnt[part + '_images'] += 1
y = os.path.join(OUT, 'data.yaml')
if not os.path.exists(y):
    open(y, 'w').write('train:\n  - images/train\n  - ../road_hazards_card_v4/images/train\nval: ../road_hazards_card_v4/images/val\nnames:\n  0: pothole\n  1: speed_bump\n')
json.dump(cnt, open(os.path.join(HERE, 'add_build_report.json'), 'w'), indent=1)
print(dict(cnt)); print('ADD BUILD OK')
