"""Run extraction over labelled frames; report per-field accuracy, calibration, cost, 5 worst failures."""
import csv, json, re, sys, collections, time
from backend import extract as ex

import os
# $ per 1M tokens. Free tier = 0; set FC_PRICE_IN/FC_PRICE_OUT to the PAID list price to report the real cost per job.
PRICE = {"in": float(os.environ.get("FC_PRICE_IN", 0)) / 1e6, "out": float(os.environ.get("FC_PRICE_OUT", 0)) / 1e6}
FIELDS = {"nameplate": ["make", "model", "serial", "manufacture_date"], "damage": ["surface", "damage_type", "size_sqft"]}
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def correct(field, pred, truth):
    if field == "size_sqft":
        try: return abs(float(pred) - float(truth)) <= 0.3 * float(truth)
        except (TypeError, ValueError): return False
    if field == "make":  # "ACME APPLIANCES" is the right make for truth "ACME": accept truth as a whole word of the answer
        return norm(truth) != "" and norm(truth) in [norm(w) for w in str(pred or "").split()]
    return norm(pred) == norm(truth) and norm(truth) != ""


D = os.environ.get("FC_DATA")  # set to data/synthetic for pipeline smoke runs; unset = the real set
RAW = D or "data/raw"
LABELS = f"{D}/labels.csv" if D else "data/labels/labels.csv"
SUFFIX = "_" + os.path.basename(D.rstrip("/\\")) if D else ""  # smoke/aug/external runs must never overwrite real results/thresholds
rows = list(csv.DictReader(open(LABELS)))
res, cost, lat, blank = [], 0.0, [], []  # blank = plates with no legible text: any confident answer is invented
for r in rows:
    time.sleep(float(os.environ.get("FC_EVAL_SLEEP", 0)))  # free tier is 15 requests/min: set 5 to stay under it
    t0 = time.time()
    out = ex.extract(r["kind"], f"{RAW}/{r['file']}", {"room": r.get("room") or "unknown", "surface": "unknown"})
    lat.append(time.time() - t0); cost += out["usage"]["in"] * PRICE["in"] + out["usage"]["out"] * PRICE["out"]
    if r["kind"] == "nameplate" and not any(r[f] for f in FIELDS["nameplate"]):
        blank.append((r["file"], [f for f in FIELDS["nameplate"] if out["fields"].get(f, {}).get("value") and out["fields"][f].get("confidence", 0) >= 0.5]))
    for f in FIELDS[r["kind"]]:
        if not r[f]: continue  # no ground truth for this field
        p = out["fields"].get(f, {})
        res.append({"file": r["file"], "field": f, "lighting": r["lighting"], "pred": p.get("value"), "truth": r[f],
                    "conf": p.get("confidence", 0), "ok": correct(f, p.get("value"), r[f])})
json.dump(res, open(f"eval/results{SUFFIX}.json", "w"), indent=1)

by = collections.defaultdict(list)
for x in res: by[(x["field"], "all")].append(x); by[(x["field"], x["lighting"])].append(x)
print("field,lighting,n,accuracy,mean_conf_when_right,mean_conf_when_wrong")
for (f, l), xs in sorted(by.items()):
    ok = [x["conf"] for x in xs if x["ok"]]; bad = [x["conf"] for x in xs if not x["ok"]]
    m = lambda a: round(sum(a) / len(a), 2) if a else "-"
    print(f"{f},{l},{len(xs)},{sum(x['ok'] for x in xs)/len(xs):.2f},{m(ok)},{m(bad)}")
if blank: print(f"\nInvented text (conf>=0.5) on {sum(bool(b[1]) for b in blank)}/{len(blank)} frames with no legible plate: {[b for b in blank if b[1]]}")
print(f"\nfiles={len(rows)} cost=${cost:.3f} (${cost/max(len(rows),1):.4f}/frame) p50 latency={sorted(lat)[len(lat)//2]:.1f}s")
print("\nFive worst failures (wrong with highest confidence):")
for x in sorted([x for x in res if not x["ok"]], key=lambda x: -x["conf"])[:5]: print(x)
