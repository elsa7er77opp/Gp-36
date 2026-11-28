"""IMU surface classification skeleton (P5.1, target A6: >= 85 % on labelled independent recordings).

Pipeline: samples (dicts from hardware/laptop/hub_link.parse_imu: t_us, axL..gzL, axR..gzR in g / dps)
 -> fixed windows -> features -> Gaussian naive Bayes -> confusion matrix. numpy only (scikit-learn is not
installed in venv). Classes: bump / pothole / smooth.

STATUS: skeleton tested on SYNTHETIC signals only (synthetic_recording). Synthetic results are NOT evidence
for A6. Window length, features and classifier are provisional choices to be revisited with real MPU6050 data.
"""
from __future__ import annotations

import numpy as np

CLASSES = ("bump", "pothole", "smooth")
CHANNELS = ("azL", "azR", "gxL", "gxR", "gyL", "gyR")


def to_array(samples) -> np.ndarray:
    """List of sample dicts -> (n, len(CHANNELS)) float array; missing readings (None) become NaN."""
    return np.array([[np.nan if s.get(c) is None else float(s[c]) for c in CHANNELS] for s in samples], float)


def windows(x: np.ndarray, length: int, step: int) -> list[np.ndarray]:
    """Fixed windows; a window with any missing value is dropped (never silently filled)."""
    if length <= 0 or step <= 0:
        raise ValueError("length and step must be positive")
    out = []
    for s in range(0, len(x) - length + 1, step):
        w = x[s:s + length]
        if not np.isnan(w).any():
            out.append(w)
    return out


def features(w: np.ndarray) -> np.ndarray:
    """Per window: for az L/R - std, peak-to-peak, min and max of (az - mean), max |jerk|;
    gyro x/y std per side; L/R az correlation and |ptp_L - ptp_R| (one-wheel vs two-wheel events)."""
    f = []
    for j in (0, 1):
        a = w[:, j] - w[:, j].mean()
        f += [a.std(), np.ptp(a), a.min(), a.max(), np.abs(np.diff(a)).max()]
    f += [w[:, k].std() for k in (2, 3, 4, 5)]
    aL, aR = w[:, 0] - w[:, 0].mean(), w[:, 1] - w[:, 1].mean()
    den = aL.std() * aR.std()
    f += [float((aL * aR).mean() / den) if den > 1e-12 else 0.0, abs(np.ptp(aL) - np.ptp(aR))]
    return np.array(f, float)


class GaussianNB:
    def fit(self, X, y):
        X, y = np.asarray(X, float), np.asarray(y)
        self.classes_ = np.unique(y)
        self.mu = np.array([X[y == c].mean(0) for c in self.classes_])
        self.var = np.array([X[y == c].var(0) for c in self.classes_]) + 1e-9 + 1e-6 * X.var(0).max()
        self.logp = np.log(np.array([(y == c).mean() for c in self.classes_]))
        return self

    def predict(self, X):
        X = np.asarray(X, float)
        ll = -0.5 * (((X[:, None, :] - self.mu) ** 2) / self.var + np.log(2 * np.pi * self.var)).sum(-1) + self.logp
        return self.classes_[ll.argmax(1)]


def confusion(y_true, y_pred, classes=CLASSES) -> np.ndarray:
    idx = {c: i for i, c in enumerate(classes)}
    m = np.zeros((len(classes), len(classes)), int)
    for t, p in zip(y_true, y_pred):
        m[idx[t], idx[p]] += 1
    return m


def accuracy(m: np.ndarray) -> float:
    """Accuracy = correctly classified windows / all windows (trace / sum)."""
    return float(np.trace(m) / m.sum()) if m.sum() else float("nan")


def synthetic_recording(label: str, n: int = 200, rate_hz: float = 100.0, seed: int = 0) -> np.ndarray:
    """SYNTHETIC test signal (not data): still vehicle (1 g on z) + noise, with one event in the middle.
    bump: smooth rise/fall on both sides; pothole: sharp dip then spike on one side; smooth: noise only."""
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 0.03, (n, len(CHANNELS)))
    x[:, 0] += 1.0; x[:, 1] += 1.0
    c = n // 2 + int(rng.integers(-n // 8, n // 8))
    if label == "bump":
        L = int(0.3 * rate_hz)
        s = 0.6 * np.sin(np.linspace(0, 2 * np.pi, L)) * rng.uniform(0.7, 1.3)
        x[c:c + L, 0] += s; x[c:c + L, 1] += s * rng.uniform(0.8, 1.2)
        x[c:c + L, 4] += 8 * np.cos(np.linspace(0, 2 * np.pi, L)); x[c:c + L, 5] += 8 * np.cos(np.linspace(0, 2 * np.pi, L))
    elif label == "pothole":
        side = int(rng.integers(0, 2))
        amp = rng.uniform(0.8, 1.5)
        x[c:c + 4, side] -= amp; x[c + 4:c + 7, side] += 1.5 * amp
        x[c:c + 7, 2 + side] += rng.uniform(15, 30)
    elif label != "smooth":
        raise ValueError(label)
    return x
