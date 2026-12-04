"""Experiment: does a bigger image / a stricter prompt help serial reading? Usage: FC_MAXSIDE=2048 python tools/serial_exp.py [hint]"""
import csv, os, sys, time
sys.path.insert(0, ".")
from backend import extract as ex
HINT = " Read the serial number character by character from the printed line, copy it exactly, and look twice at easily confused characters (5 vs S, 0 vs O vs D, 1 vs I, 8 vs B)."
if len(sys.argv) > 1 and sys.argv[1] == "hint": ex.PROMPTS["nameplate"] += HINT
rows = [r for r in csv.DictReader(open("data/labels/labels.csv", encoding="utf8")) if r["serial"] and r["usable"] == "1"]
ok = n = 0
for r in rows:
    for rep in range(2):
        for t in range(5):
            try: o = ex._extract("nameplate", "data/raw/" + r["file"], {}); break
            except Exception as e:
                if "503" not in str(e) and "429" not in str(e): raise
                time.sleep(15)
        s = (o.get("fields", {}).get("serial") or {}).get("value")
        good = (s or "").replace(" ", "").upper() == r["serial"].upper(); ok += good; n += 1
        print(r["file"], rep, s, "OK" if good else "x", flush=True); time.sleep(5)
print(f"maxside={os.environ.get('FC_MAXSIDE', 1024)} hint={'hint' in sys.argv}: serial {ok}/{n}")
