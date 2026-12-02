"""Frame quality gate. Same math is ported to Kotlin (QualityGate.kt); keep them in sync.
Thresholds are tuned on data/raw via eval/tune_quality.py, not guessed."""
import numpy as np
from PIL import Image

THRESH = {"blur": 60.0, "luma_min": 45.0, "luma_max": 235.0, "framing": 0.12}  # defaults; replaced by eval/thresholds.json if present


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
    reasons = []
    if b < t["blur"]: reasons.append("blurry")
    if l < t["luma_min"]: reasons.append("too_dark")
    if l > t["luma_max"]: reasons.append("too_bright")
    if f < t["framing"]: reasons.append("bad_framing")
    return {"blur": b, "luma": l, "framing": f, "ok": not reasons, "reasons": reasons}


import json as _j, pathlib as _p
_tp = _p.Path(__file__).parent.parent / "eval/thresholds.json"
if _tp.exists(): THRESH = _j.loads(_tp.read_text())
