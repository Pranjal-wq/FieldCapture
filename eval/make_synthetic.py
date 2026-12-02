"""PIPELINE SMOKE DATA ONLY. Never used in the eval report (brief: no fake data in the test set).
Draws nameplates and stained walls, then degrades them, with known ground truth."""
import csv, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

random.seed(7); rng = np.random.default_rng(7)
OUT = "data/synthetic"
F = ImageFont.truetype("arial.ttf", 30)
PLATES = [("ACME", "AW-40-X1", "1234567ZK", "2019-03"), ("Bosch", "WTG86400IN", "FD9012-77831", "2021-11"),
          ("Havells", "HF-220B", "HV2203991", "2022-06"), ("Rheem", "PROG50-38N", "RH0814553", "2014-08"),
          ("Voltas", "185V-DZX", "VT7741120", "2020-01"), ("Kenstar", "KS-1400", "KN55021", "2018-09")]


def nameplate(p):
    im = Image.new("RGB", (800, 560), (190, 192, 195)); d = ImageDraw.Draw(im)
    d.rectangle([30, 30, 770, 530], outline=(60, 60, 60), width=4)
    for i, t in enumerate([f"{p[0].upper()} APPLIANCES", f"MODEL: {p[1]}", f"SERIAL NO: {p[2]}", f"MFG DATE: {p[3][5:]}/{p[3][:4]}", "230V ~ 50Hz  1500W"]):
        d.text((70, 70 + i * 90), t, fill=(25, 25, 25), font=F)
    return im


def wall(size_frac, kind):
    a = rng.integers(205, 225, (560, 800, 1)).repeat(3, 2).astype("uint8"); im = Image.fromarray(a); d = ImageDraw.Draw(im)
    w, h = int(800 * size_frac), int(560 * size_frac)
    col = (150, 110, 60) if kind == "water stain" else (50, 60, 40)
    d.ellipse([400 - w // 2, 280 - h // 2, 400 + w // 2, 280 + h // 2], fill=col)
    return im.filter(ImageFilter.GaussianBlur(6))


def degrade(im, how):
    if how == "low": return Image.fromarray(np.clip(np.asarray(im) * .12 + rng.normal(0, 4, (im.height, im.width, 3)), 0, 255).astype("uint8"))
    if how == "blur": return im.filter(ImageFilter.GaussianBlur(9))
    if how == "crop": return im.crop((0, 0, 220, 160)).resize((800, 560))
    if how == "glare":
        a = np.asarray(im).astype(float); a[:, :, :] += 130 * (np.arange(800)[None, :, None] > 250); return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    return im


rows = []
for i, p in enumerate(PLATES):
    for how in (["normal", "low"] if i < 4 else ["normal", "blur", "crop"][: 2 if i == 4 else 3]):
        fn = f"np_{i}_{how}.jpg"; degrade(nameplate(p), how).save(f"{OUT}/{fn}", quality=90)
        rows.append(dict(file=fn, kind="nameplate", lighting="low" if how == "low" else "normal", usable=int(how in ("normal",)),
                         make=p[0], model=p[1], serial=p[2], manufacture_date=p[3]))
for j, (kind, frac, sq) in enumerate([("water stain", .5, 12), ("water stain", .25, 3), ("mold", .4, 8)]):
    for how in ("normal", "low"):
        fn = f"dm_{j}_{how}.jpg"; degrade(wall(frac, kind), how).save(f"{OUT}/{fn}", quality=90)
        rows.append(dict(file=fn, kind="damage", lighting="low" if how == "low" else "normal", usable=int(how == "normal"),
                         room="kitchen", surface="wall", damage_type=kind, size_sqft=sq))
cols = ["file", "kind", "lighting", "usable", "make", "model", "serial", "manufacture_date", "room", "surface", "damage_type", "size_sqft"]
with open(f"{OUT}/labels.csv", "w", newline="") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); [w.writerow({c: r.get(c, "") for c in cols}) for r in rows]
print(len(rows), "synthetic frames")
