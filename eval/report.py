"""Turns eval/results.json into eval/REPORT.md: per-field accuracy, calibration, five worst failures.
The 'cause' column is deliberately left for a human: root causes come from looking at the frame, not from a script."""
import collections, csv, json, os

D = os.environ.get("FC_DATA")
SUF = "_" + os.path.basename(D.rstrip("/\\")) if D else ""
res = json.load(open(f"eval/results{SUF}.json"))
labels = {r["file"]: r for r in csv.DictReader(open(f"{D}/labels.csv" if D else "data/labels/labels.csv"))}
pct = lambda a, n: f"{100 * a / n:.0f}% ({a}/{n})" if n else "-"
out = [f"# Eval report{' (SYNTHETIC SMOKE DATA - NOT A RESULT)' if D else ''}\n",
       f"Frames: {len(labels)}  | nameplates: {sum(l['kind']=='nameplate' for l in labels.values())}"
       f"  | low-light: {sum(l['lighting']=='low' for l in labels.values())}\n",
       "## Accuracy per field\n", "| field | all | normal light | low light | usable frames only |", "|---|---|---|---|---|"]
for f in sorted({x["field"] for x in res}):
    xs = [x for x in res if x["field"] == f]
    g = lambda sel: pct(sum(x["ok"] for x in sel), len(sel))
    out.append(f"| {f} | {g(xs)} | {g([x for x in xs if x['lighting']!='low'])} | {g([x for x in xs if x['lighting']=='low'])} "
               f"| {g([x for x in xs if labels[x['file']]['usable']=='1'])} |")
out += ["\n## Confidence calibration\n", "Do scores drop when the answer is wrong? Mean confidence, right vs wrong, and accuracy per confidence bin.\n",
        "| confidence bin | n | accuracy |", "|---|---|---|"]
for lo, hi in [(0, .5), (.5, .8), (.8, .95), (.95, 1.01)]:
    xs = [x for x in res if lo <= x["conf"] < hi]
    out.append(f"| {lo:.2f}-{min(hi,1):.2f} | {len(xs)} | {pct(sum(x['ok'] for x in xs), len(xs))} |")
r, w = [x["conf"] for x in res if x["ok"]], [x["conf"] for x in res if not x["ok"]]
out.append(f"\nMean confidence when right: {sum(r)/max(len(r),1):.2f}; when wrong: {sum(w)/max(len(w),1):.2f}\n")
out += ["## Five worst failures (wrong, highest confidence)\n", "| frame | field | predicted | truth | conf | cause (fill in by hand) |", "|---|---|---|---|---|---|"]
for x in sorted([x for x in res if not x["ok"]], key=lambda x: -x["conf"])[:5]:
    out.append(f"| {x['file']} | {x['field']} | {x['pred']} | {x['truth']} | {x['conf']:.2f} | TODO |")
open(f"eval/REPORT{SUF}.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print(f"wrote eval/REPORT{SUF}.md")
