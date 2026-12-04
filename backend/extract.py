"""Vision extraction. One call per capture; returns {field: {value, confidence}}."""
import base64, io, json, os, re
from PIL import Image

PROVIDER = os.environ.get("FC_PROVIDER", "gemini")  # gemini (free tier) | anthropic
MODEL = os.environ.get("FC_MODEL", "claude-sonnet-5-5" if PROVIDER == "anthropic" else "gemini-3.5-flash-lite")  # 2.5-flash 404s for new keys; run eval/list_models.py to see what your key can use

PROMPTS = {
 "nameplate": ('Read this appliance nameplate/label. Return ONLY JSON: {"make":{"value":str|null,"confidence":0-1},'
   '"model":{...},"serial":{...},"manufacture_date":{"value":"YYYY-MM" or "YYYY" or null,"confidence":0-1}}. '
   'Use null with confidence 0 for anything you cannot read. Never guess characters; if unsure lower confidence. '
   'For the serial number, copy it character by character from the printed line and look twice at easily confused characters (5 vs S, 0 vs O vs D, 1 vs I, 8 vs B). '
   'Confidence = your probability the value is exactly right.'),
 "damage": ('Inspect this photo of possible water damage. Context from the tech: room="{room}", surface="{surface}". '
   'Return ONLY JSON: {{"room":{{"value":str,"confidence":0-1}},"surface":{{"value":"wall|ceiling|floor|cabinet|other","confidence":0-1}},'
   '"damage_type":{{"value":"water stain|sagging|mold|peeling paint|swelling|soft|crack|none","confidence":0-1}},'
   '"size_sqft":{{"value":number|null,"confidence":0-1}}}}. size_sqft is a rough visual estimate of the damaged area; '
   'there is no depth sensor so give low confidence (<=0.5) unless a size reference is visible. Confidence = probability correct.'),
}


def _jpeg_b64(path_or_bytes, maxside=int(os.environ.get("FC_MAXSIDE", 1024))) -> str:
    img = Image.open(io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, bytes) else path_or_bytes).convert("RGB")
    img.thumbnail((maxside, maxside))
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


def parse_json(text: str) -> dict:
    # first JSON object only: the greedy regex swallowed trailing text/second object and crashed on a real low-light frame
    i = text.find("{")
    if i < 0: return {}
    try: return json.JSONDecoder().raw_decode(text[i:])[0]
    except json.JSONDecodeError: return {}  # unreadable answer = no fields (needs_review downstream), never a 500 that wedges the app's queue


def clip_date(out: dict) -> dict:
    """Spec is YYYY-MM|YYYY; the model sometimes keeps the day printed on the plate (2017-07-10). Clip it so the format is stable."""
    d = (out.get("fields", {}).get("manufacture_date") or {})
    if isinstance(d.get("value"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d["value"]): d["value"] = d["value"][:7]
    return out


KEY = {"nameplate": ("make", "model"), "damage": ("damage_type", "size_sqft")}


def _empty(kind: str, out: dict) -> bool:
    """Model answered but nothing usable survived parsing (seen live: damage photo -> only the spoken room/surface)."""
    return not any((out["fields"].get(k) or {}).get("value") not in (None, "") for k in KEY.get(kind, ()))


def flag_serial(out: dict) -> dict:
    """Serial is the weakest field (near-miss characters at high confidence, see eval): never trust it unreviewed."""
    s = out.get("fields", {}).get("serial")
    if isinstance(s, dict) and s.get("value"): s["needs_review"] = True
    return out


def extract(kind: str, image, ctx: dict, client=None, tries: int = 4) -> dict:
    """Retries transient 429/503 with backoff (free tier sheds load) and one extra pass on an empty answer;
    other errors raise so the app's queue retries later."""
    import time
    empty_retries = 1
    for i in range(tries):
        try:
            out = _extract(kind, image, ctx, client)
            if kind in KEY and _empty(kind, out) and empty_retries:
                empty_retries -= 1; continue
            return flag_serial(clip_date(out)) if kind == "nameplate" else out
        except Exception as e:
            transient = any(c in str(e) for c in ("429", "503", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "overloaded"))
            if not transient or i == tries - 1: raise
            time.sleep(2 ** (i + 1))


def _extract(kind: str, image, ctx: dict, client=None) -> dict:
    prompt = PROMPTS[kind].format(**ctx) if kind == "damage" else PROMPTS[kind]
    if PROVIDER == "gemini":
        from google import genai
        from google.genai import types
        client = client or genai.Client()  # reads GEMINI_API_KEY / GOOGLE_API_KEY
        r = client.models.generate_content(model=MODEL, contents=[
            types.Part.from_bytes(data=base64.b64decode(_jpeg_b64(image)), mime_type="image/jpeg"), prompt],
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
        u = r.usage_metadata
        return {"fields": parse_json(r.text or ""), "usage": {"in": u.prompt_token_count or 0, "out": u.candidates_token_count or 0}}
    if client is None:
        import anthropic; client = anthropic.Anthropic()
    r = client.messages.create(model=MODEL, max_tokens=400, messages=[{"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _jpeg_b64(image)}},
        {"type": "text", "text": prompt}]}])
    u = r.usage
    return {"fields": parse_json(r.content[0].text), "usage": {"in": u.input_tokens, "out": u.output_tokens}}


def note_fields(text: str) -> dict:
    """Notes are parsed without an LLM: cheap, offline-capable, deterministic."""
    t = text.strip()
    f = {"text": {"value": t, "confidence": 1.0}}
    low = t.lower()
    for kw, tag in (("soft", "soft_material"), ("wet", "moisture"), ("mold", "mold"), ("smell", "odor"), ("leak", "active_leak"), ("crack", "crack")):
        if kw in low:
            f.setdefault("tags", {"value": [], "confidence": 0.8})["value"].append(tag)
    m = re.search(r"\b(?:by|near|under|behind|at)\s+(?:the\s+)?([a-z ]{3,30})", low)
    if m: f["location"] = {"value": m.group(1).strip(), "confidence": 0.6}
    return f
