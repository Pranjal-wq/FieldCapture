"""Degraded variants of the user's OWN labelled photos (data/raw) -> data/aug, with truth copied from the original.
`usable` for a variant is a RULE (is the text still legible?), not a human judgement, so it is circular for tuning:
use this set to stress the pipeline, report it separately from the real set, never as the headline number."""
import csv, pathlib
import numpy as np
from PIL import Image, ImageFilter

RAW, OUT = "data/raw", pathlib.Path("data/aug")
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(0)
COLS = ["file", "kind", "lighting", "usable", "make", "model", "serial", "manufacture_date", "room", "surface", "damage_type", "size_sqft"]


def dark(im, k):
    a = np.asarray(im, float) * k + rng.normal(0, 3, (im.height, im.width, 3))
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def motion(im, n=40):  # horizontal smear, like a moving head
    a = np.asarray(im, float)
    return Image.fromarray((sum(np.roll(a, s - n // 2, axis=1) for s in range(n)) / n).astype("uint8"))


def far(im):  # plate fills 40% of the frame: text is small
    c = Image.new("RGB", im.size, (110, 110, 110))
    s = im.resize((int(im.width * .4), int(im.height * .4)))
    c.paste(s, ((im.width - s.width) // 2, (im.height - s.height) // 2))
    return c


def lowres(im):
    s = im.copy()
    s.thumbnail((480, 480))
    return s


def glare(im):  # soft hot spot, like a phone flash on a glossy label
    a = np.asarray(im, float)
    x, y = np.linspace(-1, 1, im.width)[None, :, None], np.linspace(-1, 1, im.height)[:, None, None]
    return Image.fromarray(np.clip(a + 200 * np.exp(-((x - .3) ** 2 + (y + .2) ** 2) / .08), 0, 255).astype("uint8"))


# name: (function, lighting, text still legible?)
VARIANTS = {
    "low": (lambda im: dark(im, .30), "low", 1), "verylow": (lambda im: dark(im, .08), "low", 0),
    "blur_mild": (lambda im: im.filter(ImageFilter.GaussianBlur(3)), "normal", 1),
    "blur_heavy": (lambda im: im.filter(ImageFilter.GaussianBlur(14)), "normal", 0),
    "motion": (motion, "normal", 0), "far": (far, "normal", 0),
    "rot180": (lambda im: im.rotate(180), "normal", 1), "rot90": (lambda im: im.rotate(90, expand=True), "normal", 1),
    "lowres": (lowres, "normal", 1), "glare": (glare, "normal", 1),
}

rows = []
for r in csv.DictReader(open("data/labels/labels.csv")):
    truth = any(r[f] for f in ("make", "model", "serial", "manufacture_date", "damage_type", "size_sqft"))
    if r["usable"] != "1" or not (truth or r["kind"] == "damage"): continue  # only clean originals that a human can read
    im = Image.open(f"{RAW}/{r['file']}").convert("RGB")
    im.thumbnail((1600, 1600))
    for name, (fn, light, legible) in VARIANTS.items():
        if r["lighting"] == "low" and name in ("low", "verylow", "glare"): continue  # already dark
        fn_out = f"{pathlib.Path(r['file']).stem}__{name}.jpg"
        fn(im).convert("RGB").save(OUT / fn_out, quality=90)
        rows.append({**r, "file": fn_out, "lighting": light if r["lighting"] != "low" else "low", "usable": int(legible)})
with open(OUT / "labels.csv", "w", newline="") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerows([{c: x.get(c, "") for c in COLS} for x in rows])
print(len(rows), "variants from", len({x["file"].split("__")[0] for x in rows}), "originals")
