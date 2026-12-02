"""Deterministic observation -> line item mapping. LLM extracts facts; code prices them."""
import json, pathlib

CATALOG = {i["code"]: i for i in json.loads((pathlib.Path(__file__).parent.parent / "schema/line_items.json").read_text())}


def _item(code, qty, reason, cap_id, conf):
    c = CATALOG[code]
    return {"code": code, "qty": round(qty, 1), "unit": c["unit"], "reason": reason,
            "source_capture": cap_id, "confidence": round(conf, 2), "est_cost": round(qty * c["unit_price"], 2)}


def map_capture(cap: dict) -> list:
    f, cid = cap["fields"], cap["capture_id"]
    v = lambda k: (f.get(k) or {}).get("value")
    cf = lambda k: (f.get(k) or {}).get("confidence", 0.0)
    out = []
    if cap["kind"] == "nameplate":
        out.append(_item("APPL-INSPECT-EA", 1, f"Appliance {v('make')} {v('model')} documented", cid, cf("model")))
    if cap["kind"] != "damage":
        return out
    surface, dtype, sqft = (v("surface") or "").lower(), (v("damage_type") or "").lower(), v("size_sqft")
    if not isinstance(sqft, (int, float)) or sqft <= 0:
        return out  # no size => no quantity; a human must measure. Don't invent one.
    conf = min(cf("damage_type"), cf("size_sqft"), cf("surface"))
    why = f"{dtype} on {surface} in {v('room')}"
    mold = "mold" in dtype
    if "ceiling" in surface:
        out.append(_item("CEIL-RR-SF" if dtype in ("water stain", "sagging", "mold") else "DRY-PATCH-SF", sqft, why, cid, conf))
    elif "floor" in surface:
        out.append(_item("SUBFLR-RR-SF" if dtype in ("soft", "rot", "swelling") else "FLR-RR-SF", sqft, why, cid, conf))
    elif "cabinet" in surface:
        out.append(_item("CAB-RR-LF", max(sqft / 6, 1), why, cid, conf))  # ~6 sqft face per linear ft
    else:  # wall and unknown
        out.append(_item("DRY-RR-SF" if dtype in ("water stain", "sagging", "mold", "swelling") else "DRY-PATCH-SF", sqft, why, cid, conf))
        out.append(_item("PAINT-SF", sqft * 1.5, "repaint beyond patch area", cid, conf))
    if mold:
        out.append(_item("MOLD-TREAT-SF", sqft, "mold present", cid, conf))
    return out
