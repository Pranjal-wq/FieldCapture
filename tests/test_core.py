import numpy as np
from PIL import Image, ImageFilter
from backend import quality
from backend.linemap import map_capture
from backend import extract as ex
from backend.extract import clip_date, flag_serial, note_fields, parse_json


def _noise(seed=0): return Image.fromarray(np.random.default_rng(seed).integers(0, 255, (400, 300, 3), dtype=np.uint8))


def test_sharp_ok_blur_and_dark_caught():
    sharp = _noise()
    assert quality.assess(sharp)["ok"]
    assert "blurry" in quality.assess(sharp.filter(ImageFilter.GaussianBlur(8)))["reasons"]
    dark = Image.fromarray((np.asarray(sharp) * 0.1).astype("uint8"))
    assert "too_dark" in quality.assess(dark)["reasons"]
    # mean stays mid-grey (auto-exposure) but the brightest pixels are still dim
    dim = Image.fromarray(np.random.default_rng(1).integers(70, 110, (400, 300, 3), dtype=np.uint8))
    assert "too_dark" in quality.assess(dim)["reasons"]


def test_linemap_wall_stain_and_no_size():
    f = lambda **k: {n: {"value": v, "confidence": .9} for n, v in k.items()}
    cap = {"capture_id": "c1", "kind": "damage", "fields": f(room="kitchen", surface="wall", damage_type="water stain", size_sqft=10)}
    codes = [i["code"] for i in map_capture(cap)]
    assert codes == ["DRY-RR-SF", "PAINT-SF"]
    cap["fields"]["size_sqft"]["value"] = None
    assert map_capture(cap) == []


def test_note_and_json():
    assert "soft_material" in note_fields("subfloor soft by the cabinet")["tags"]["value"]
    assert parse_json('x ```{"a":1}``` y') == {"a": 1}
    assert parse_json('{"a":1}\n{"b":2}') == {"a": 1}  # real model output: two objects
    assert parse_json('{"a":1} trailing {note}') == {"a": 1}
    assert parse_json('{"a":1') == {} and parse_json("none") == {}


def test_low_confidence_and_note_need_review():
    f = lambda c, **k: {n: {"value": v, "confidence": c} for n, v in k.items()}
    cap = {"capture_id": "c1", "kind": "damage", "fields": f(.2, room="k", surface="wall", damage_type="water stain", size_sqft=10)}
    assert all(i["needs_review"] for i in map_capture(cap))
    note = {"capture_id": "n1", "kind": "note", "fields": note_fields("subfloor soft by the cabinet")}
    li = map_capture(note)[0]
    assert li["code"] == "SUBFLR-RR-SF" and li["qty"] is None and li["needs_review"]


def test_nameplate_rules():
    f = lambda **k: {n: {"value": v, "confidence": c} for n, (v, c) in k.items()}
    ok = {"capture_id": "a", "kind": "nameplate", "fields": f(make=("ACME", .99), model=("X1", .99))}
    assert [i["needs_review"] for i in map_capture(ok)] == [False]
    junk = {"capture_id": "b", "kind": "nameplate", "fields": f(make=(None, 0), model=("VCBOCAIH", .6))}
    assert map_capture(junk)[0]["needs_review"] is True
    empty = {"capture_id": "c", "kind": "nameplate", "fields": f(make=(None, 0), model=(None, 0))}
    assert map_capture(empty) == []

def test_clip_date():
    f = lambda v: clip_date({"fields": {"manufacture_date": {"value": v, "confidence": .9}}})["fields"]["manufacture_date"]["value"]
    assert f("2017-07-10") == "2017-07" and f("2024-12") == "2024-12" and f("2013") == "2013" and f(None) is None
    assert clip_date({"fields": {}}) == {"fields": {}}


def test_empty_answer_is_retried_and_serial_flagged(monkeypatch):
    answers = iter([{"fields": {}, "usage": {}}, {"fields": {"make": {"value": "ACME", "confidence": .9}, "serial": {"value": "S1", "confidence": .9}}, "usage": {}}])
    monkeypatch.setattr(ex, "_extract", lambda *a: next(answers))
    out = ex.extract("nameplate", None, {})
    assert out["fields"]["make"]["value"] == "ACME" and out["fields"]["serial"]["needs_review"] is True
    assert "needs_review" not in flag_serial({"fields": {"serial": {"value": None}}})["fields"]["serial"]
