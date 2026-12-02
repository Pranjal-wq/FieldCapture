"""Pick quality thresholds by sweeping each one against the human 'usable' label (maximise F1 on retake-needed)."""
import csv, itertools, json, sys, pathlib
from PIL import Image
from backend import quality

rows = list(csv.DictReader(open("data/labels/labels.csv")))
feat = []
for r in rows:
    g = quality._gray(Image.open(f"data/raw/{r['file']}"))
    feat.append((quality.blur_score(g), float(g.mean()), quality.framing_score(g), r["usable"] == "1"))


def f1(t):
    tp = fp = fn = 0
    for b, l, f, usable in feat:
        flag = b < t["blur"] or l < t["luma_min"] or l > t["luma_max"] or f < t["framing"]  # flag = ask retake
        tp += flag and not usable; fp += flag and usable; fn += (not flag) and not usable
    return 2 * tp / max(2 * tp + fp + fn, 1), tp, fp, fn


grid = {"blur": [10, 20, 30, 45, 60, 80, 120, 200], "luma_min": [25, 35, 45, 55, 70], "luma_max": [225, 240, 250],
        "framing": [0.05, 0.08, 0.12, 0.16, 0.2]}
best = max((dict(zip(grid, c)) for c in itertools.product(*grid.values())), key=lambda t: (f1(t)[0], -f1(t)[2]))
score, tp, fp, fn = f1(best)
print(json.dumps({"thresholds": best, "f1": round(score, 3), "retakes_caught": tp, "false_alarms": fp, "missed_bad": fn, "n": len(feat)}, indent=1))
pathlib.Path("eval/thresholds.json").write_text(json.dumps(best))
