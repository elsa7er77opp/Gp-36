"""Stage 45s: PAPER-PROTOCOL split of CARD for comparison with arXiv 2605.05014 (Table 6: random 70/20/10 split of the
annotated frames). All 15,368 labelled frames of road_hazards_card_v4 (same resized images, same labels) are pooled and
split at random by FRAME (seed 0) into train 70 % / val 20 % / test 10 %. Neighbouring frames of one sequence can fall into
different splits, exactly as in the paper: this number is ONLY for the comparison with the paper, never a 'new places' claim.
Output: NEW folder road_hazards_card_paper (copies; v4 untouched). data.yaml has no test key; data_test.yaml is for the one
test evaluation."""
import os, random, shutil, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V4, OUT = os.path.join(ROOT, 'data', 'road_hazards_card_v4'), os.path.join(ROOT, 'data', 'road_hazards_card_paper')
items = sorted((sp, f[:-4]) for sp in ('train', 'val', 'test') for f in os.listdir(os.path.join(V4, 'images', sp)) if f.endswith('.jpg'))
random.Random(0).shuffle(items)
n = len(items); cut1, cut2 = int(0.7 * n), int(0.9 * n)
new = {k: ('train' if i < cut1 else 'val' if i < cut2 else 'test') for i, k in enumerate(items)}
cnt = collections.Counter()
for (sp, st), ns in new.items():
    for kind, ext in (('images', '.jpg'), ('labels', '.txt')):
        src = os.path.join(V4, kind, sp, st + ext); dst = os.path.join(OUT, kind, ns, st + ext)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not os.path.exists(dst): shutil.copyfile(src, dst)
    for l in open(os.path.join(V4, 'labels', sp, st + '.txt')).read().split('\n'):
        if l.strip(): cnt['%s_%s' % (ns, l.split()[0])] += 1
    cnt[ns + '_images'] += 1
for name, extra in (('data.yaml', ''), ('data_test.yaml', 'test: images/test\n')):
    p = os.path.join(OUT, name)
    if not os.path.exists(p): open(p, 'w').write('train: images/train\nval: images/val\n' + extra + 'names:\n  0: pothole\n  1: speed_bump\n')
json.dump(dict(counts=cnt, n=n, seed=0, rule='random by frame 70/20/10'), open(os.path.join(HERE, 'paper_split_report.json'), 'w'), indent=1)
print(dict(cnt)); print('PAPER SPLIT OK')
