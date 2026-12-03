import os
"""Pick quality thresholds by sweeping each one against the human 'usable' label (maximise F1 on retake-needed)."""
import csv, itertools, json, sys, pathlib
import numpy as np
from PIL import Image
from backend import quality

D = os.environ.get("FC_DATA")  # set to data/synthetic for pipeline smoke runs; unset = the real set
RAW = D or "data/raw"
LABELS = f"{D}/labels.csv" if D else "data/labels/labels.csv"
SUFFIX = "_" + os.path.basename(D.rstrip("/\\")) if D else ""  # smoke/aug/external runs must never overwrite real results/thresholds
rows = list(csv.DictReader(open(LABELS)))
feat = []
for r in rows:
    g = quality._gray(Image.open(f"{RAW}/{r['file']}"))
    feat.append((quality.blur_score(g), float(g.mean()), quality.framing_score(g), r["usable"] == "1", float(np.percentile(g, 95))))


def f1(t):
    tp = fp = fn = 0
    for b, l, f, usable, p95 in feat:
        flag = b < t["blur"] or l < t["luma_min"] or p95 < t["highlight_min"] or l > t["luma_max"] or f < t["framing"]  # flag = ask retake
        tp += flag and not usable; fp += flag and usable; fn += (not flag) and not usable
    return 2 * tp / max(2 * tp + fp + fn, 1), tp, fp, fn


grid = {"blur": [10, 20, 30, 45, 60, 80, 120, 200], "luma_min": [25, 35, 45, 55, 70], "luma_max": [225, 240, 250],
        "framing": [0.05, 0.08, 0.12, 0.16, 0.2], "highlight_min": [120, 140, 155, 170, 185, 200]}
best = max((dict(zip(grid, c)) for c in itertools.product(*grid.values())), key=lambda t: (f1(t)[0], -f1(t)[2]))
score, tp, fp, fn = f1(best)
print(json.dumps({"thresholds": best, "f1": round(score, 3), "retakes_caught": tp, "false_alarms": fp, "missed_bad": fn, "n": len(feat)}, indent=1))
pathlib.Path(f"eval/thresholds{SUFFIX}.json").write_text(json.dumps(best))
print("\nPaste into QualityGate.kt (QualityThresholds defaults) so phone and server agree:")
print(f"data class QualityThresholds(val blur: Double = {best['blur']}.0, val lumaMin: Double = {best['luma_min']}.0, "
      f"val lumaMax: Double = {best['luma_max']}.0, val highlightMin: Double = {best['highlight_min']}.0, val framing: Double = {best['framing']})")
