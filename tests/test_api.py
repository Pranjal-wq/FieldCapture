import io, pathlib, numpy as np
from PIL import Image
from fastapi.testclient import TestClient
from backend import app as appmod, extract


def _client(tmp_path, monkeypatch):
    monkeypatch.setattr(appmod, "STORE", tmp_path); monkeypatch.chdir(tmp_path)
    return TestClient(appmod.app)


def test_note_is_idempotent(tmp_path, monkeypatch):
    c = _client(tmp_path, monkeypatch)
    d = dict(job_id="j1", capture_id="c1", kind="note", captured_at="t", text="subfloor soft by the cabinet")
    assert c.post("/capture", data=d).json()["status"] == "ok"
    assert c.post("/capture", data=d).json()["status"] == "duplicate"  # queue retry after lost response
    assert len(c.get("/job/j1").json()["captures"]) == 1


def test_damage_to_line_items_and_low_quality_caps_confidence(tmp_path, monkeypatch):
    fake = lambda kind, raw, ctx: {"usage": {"in": 1, "out": 1}, "fields": {
        "damage_type": {"value": "water stain", "confidence": .9}, "size_sqft": {"value": 8, "confidence": .8}}}
    monkeypatch.setattr(appmod.ex, "extract", fake)
    c = _client(tmp_path, monkeypatch)
    flat = io.BytesIO(); Image.fromarray(np.full((200, 200, 3), 128, "uint8")).save(flat, "JPEG")  # blurry by construction
    r = c.post("/capture", data=dict(job_id="j2", capture_id="c1", kind="damage", captured_at="t", room="kitchen", surface="north wall"),
               files={"image": ("f.jpg", flat.getvalue(), "image/jpeg")}).json()["job"]
    assert r["captures"][0]["fields"]["size_sqft"]["confidence"] == 0.5
    assert r["captures"][0]["fields"]["room"]["confidence"] == 1.0


def test_rejects_path_traversal(tmp_path, monkeypatch):
    c = _client(tmp_path, monkeypatch)
    r = c.post("/capture", data=dict(job_id="j", capture_id="../../x", kind="note", captured_at="t", text="a"))
    assert r.status_code == 400


def test_same_nameplate_twice_is_one_line_item(tmp_path, monkeypatch):
    fake = lambda kind, raw, ctx: {"usage": {"in": 1, "out": 1}, "fields": {
        "make": {"value": "ACME", "confidence": .99}, "model": {"value": "X1", "confidence": .99}}}
    monkeypatch.setattr(appmod.ex, "extract", fake)
    c = _client(tmp_path, monkeypatch)
    img = io.BytesIO(); Image.fromarray(np.random.default_rng(0).integers(0, 255, (200, 200, 3), dtype=np.uint8)).save(img, "JPEG")
    for cid in ("a", "b"):
        j = c.post("/capture", data=dict(job_id="j3", capture_id=cid, kind="nameplate", captured_at="t"),
                   files={"image": ("f.jpg", img.getvalue(), "image/jpeg")}).json()["job"]
    assert len(j["captures"]) == 2 and len(j["line_items"]) == 1
