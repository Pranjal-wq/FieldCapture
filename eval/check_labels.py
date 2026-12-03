"""Run before the eval: every photo in data/raw has a label row and every row has a photo; flags blank truth and counts."""
import csv, pathlib, collections
rows = list(csv.DictReader(open("data/labels/labels.csv")))
files = {p.name for p in pathlib.Path("data/raw").glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")}
labelled = {r["file"] for r in rows}
print("photos without a label row:", sorted(files - labelled) or "none")
print("label rows without a photo:", sorted(labelled - files) or "none")
for r in rows:
    if r["kind"] == "nameplate" and r["usable"] == "1" and not (r["make"] or r["model"]): print("usable nameplate with no make/model truth:", r["file"])
    if r["kind"] == "damage" and not (r["damage_type"] and r["size_sqft"]): print("damage row missing damage_type/size_sqft:", r["file"])
c = collections.Counter((r["kind"], r["lighting"], r["usable"]) for r in rows)
print(f"{len(rows)} labelled (brief wants >=40, 8-10 low light):", dict(c))
