"""Run in the MAIN venv: CombinedDetector.predict directly on frames saved as .npy. Prints JSON."""
import json
import sys
from pathlib import Path

import numpy as np
import yaml

root, cfg_path, frames_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(root))
from perception.detectors import CombinedDetector  # noqa: E402

cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
hz, cc = cfg["hazard"], cfg["coco"]
det = CombinedDetector({**hz, "weights": root / hz["weights"]}, {**cc, "weights": root / cc["weights"]})
out = []
for f in sorted(frames_dir.glob("*.npy")):
    dets, _, _ = det.predict(np.load(f))
    out.append([(d.ns, d.cls_id, d.name, d.conf, *d.xyxy) for d in dets])
print(json.dumps(out))
