"""Gate: exit 0 (= go on with the paper protocol) unless Run 3 reached AP50 >= 0.90 for BOTH classes on CARD val."""
import re, sys, os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'runs', 'card_C_11n_tgt_s0_CARDVAL.txt')
if not os.path.exists(p): print('Run 3 result missing -> go on'); sys.exit(0)
t = open(p, errors='ignore').read().replace('\r', '\n'); ap = {}
for c in ('pothole', 'speed_bump'):
    m = re.findall(r'^\s+%s\s+\d+\s+\d+\s+[\d.]+\s+[\d.]+\s+([\d.]+)' % c, t, re.M)
    ap[c] = float(m[-1]) if m else 0.0
print('Run 3 CARD val AP50:', ap)
sys.exit(1 if all(v >= 0.90 for v in ap.values()) else 0)
