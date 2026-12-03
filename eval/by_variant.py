"""Per-variant view of the augmented run: extraction accuracy and what the quality gate says. Needs run_eval with FC_DATA=data/aug first."""
import csv, collections, json
from PIL import Image
from backend import quality

rows = {r["file"]: r for r in csv.DictReader(open("data/aug/labels.csv"))}
res = json.load(open("eval/results_aug.json"))
acc = collections.defaultdict(list)
for x in res: acc[x["file"].split("__")[1].split(".")[0]].append(x["ok"])
gate = collections.defaultdict(lambda: [0, 0, 0, 0])  # flagged&bad, flagged&good(false alarm), passed&bad(missed), passed&good
for fn, r in rows.items():
    flagged = not quality.assess(Image.open(f"data/aug/{fn}"))["ok"]
    usable = r["usable"] == "1"
    gate[fn.split("__")[1].split(".")[0]][(0 if not usable else 1) if flagged else (2 if not usable else 3)] += 1
print("variant        n_fields  extraction_acc | gate: caught_bad  false_alarm  missed_bad  passed_good  (usable by rule)")
for v in sorted(gate):
    a = acc[v]; g = gate[v]; u = rows[next(f for f in rows if f.endswith(f"__{v}.jpg"))]["usable"]
    print(f"{v:<14} {len(a):>7}  {sum(a)/max(len(a),1):>13.2f} | {g[0]:>10} {g[1]:>12} {g[2]:>11} {g[3]:>12}   usable={u}")
