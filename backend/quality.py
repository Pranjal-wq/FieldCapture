"""Frame quality gate. Same math is ported to Kotlin (QualityGate.kt); keep them in sync.
Thresholds are tuned on data/raw via eval/tune_quality.py, not guessed."""
import numpy as np
from PIL import Image

# Same cutoffs as QualityGate.kt, measured on the 8 real walk frames from 2026-12-02.
# Readable plates: blur 164-675, p95 luma 193-219. Unreadable: blur 47 and 83, p95 luma ~156.
# Mean luma stayed >= 80 under phone auto-exposure, so darkness is the 95th percentile, not the mean.
THRESH = {"blur": 120.0, "luma_min": 45.0, "luma_max": 235.0, "highlight_min": 170.0, "framing": 0.12}


def _gray(img: Image.Image, side: int = 320) -> np.ndarray:
    img = img.convert("L")
    img.thumbnail((side, side))  # fixed scale so blur score is resolution-independent
    return np.asarray(img, dtype=np.float32)


def blur_score(g: np.ndarray) -> float:
    # variance of 4-neighbour Laplacian
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def framing_score(g: np.ndarray) -> float:
    # fraction of edge energy in the central 60% box; low => subject is off-centre or absent
    gy, gx = np.abs(np.diff(g, axis=0))[:, :-1], np.abs(np.diff(g, axis=1))[:-1, :]
    e = gx + gy
    h, w = e.shape
    c = e[int(h * .2):int(h * .8), int(w * .2):int(w * .8)].sum()
    t = e.sum() + 1e-6
    return float(c / t)


def assess(img: Image.Image, thresh: dict = None) -> dict:
    t = thresh or THRESH
    g = _gray(img)
    b, l, f = blur_score(g), float(g.mean()), framing_score(g)
    p95 = float(np.percentile(g, 95))
    reasons = []
    if b < t["blur"]: reasons.append("blurry")
    if l < t["luma_min"] or p95 < t.get("highlight_min", 170.0): reasons.append("too_dark")
    if l > t["luma_max"]: reasons.append("too_bright")
    if f < t["framing"]: reasons.append("bad_framing")
    if "too_dark" in reasons:  # a dark frame always looks blurry; the fix is light, not stillness
        reasons.sort(key=lambda r: 0 if r == "too_dark" else 1)
    return {"blur": b, "luma": l, "highlight": p95, "framing": f, "ok": not reasons, "reasons": reasons}


import json as _j, pathlib as _p
_tp = _p.Path(__file__).parent.parent / "eval/thresholds.json"
if _tp.exists(): THRESH = _j.loads(_tp.read_text())
