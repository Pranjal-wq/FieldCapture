"""FieldCapture backend. Run: uvicorn backend.app:app --host 0.0.0.0 --port 8000"""
import json, pathlib, re, time
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from PIL import Image
import io
from . import quality, extract as ex
from .linemap import map_capture

app = FastAPI()
STORE = pathlib.Path("jobs"); STORE.mkdir(exist_ok=True)


def _job_path(job_id):
    if not re.fullmatch(r"[\w-]{1,64}", job_id): raise HTTPException(400, "bad job_id")  # ids become filenames
    return STORE / f"{job_id}.json"


def _load(job_id):
    p = _job_path(job_id)
    return json.loads(p.read_text()) if p.exists() else {"job_id": job_id, "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "captures": [], "line_items": []}


@app.post("/capture")
async def capture(job_id: str = Form(...), capture_id: str = Form(...), kind: str = Form(...), captured_at: str = Form(...),
                  room: str = Form(""), surface: str = Form(""), text: str = Form(""), retakes: int = Form(0),
                  image: UploadFile = File(None)):
    if not re.fullmatch(r"[\w-]{1,64}", capture_id) or kind not in ("nameplate", "damage", "note"):
        raise HTTPException(400, "bad capture_id or kind")
    job = _load(job_id)
    if any(c["capture_id"] == capture_id for c in job["captures"]):
        return {"status": "duplicate", "job": job}  # idempotent: queue retries must never double-count
    cap = {"capture_id": capture_id, "kind": kind, "captured_at": captured_at, "image_file": None,
           "quality": {"retakes": retakes}, "fields": {}}
    if kind == "note":
        cap["fields"] = ex.note_fields(text)
    else:
        raw = await image.read()
        q = quality.assess(Image.open(io.BytesIO(raw)))
        cap["quality"].update({k: q[k] for k in ("blur", "luma", "highlight", "framing")})
        res = ex.extract(kind, raw, {"room": room or "unknown", "surface": surface or "unknown"})
        cap["fields"] = res["fields"]; cap["usage"] = res["usage"]
        if not q["ok"]:  # shaky frame => don't let confidence stay high
            for f in cap["fields"].values():
                if isinstance(f, dict) and "confidence" in f: f["confidence"] = min(f["confidence"], 0.5)
        if room and kind == "damage": cap["fields"]["room"] = {"value": room, "confidence": 1.0}  # tech's word beats model
        if surface and kind == "damage": cap["fields"]["surface"] = {"value": surface, "confidence": 1.0}
        (STORE / "img").mkdir(exist_ok=True)
        fn = STORE / "img" / f"{capture_id}.jpg"; fn.write_bytes(raw); cap["image_file"] = str(fn)
    job["captures"].append(cap)
    seen, items = set(), []
    for li in (li for c in job["captures"] for li in map_capture(c)):
        if (li["code"], li["reason"]) not in seen:  # same appliance photographed twice must not be quoted twice
            seen.add((li["code"], li["reason"])); items.append(li)
    job["line_items"] = items
    _job_path(job_id).write_text(json.dumps(job, indent=1))
    return {"status": "ok", "job": job}


@app.post("/quality")
async def check(image: UploadFile = File(...)):
    return quality.assess(Image.open(io.BytesIO(await image.read())))


@app.get("/job/{job_id}")
def get_job(job_id: str): return _load(job_id)
