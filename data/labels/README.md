# labels.csv format (you fill this in by hand from your own photos)
Put photos in data/raw/. One row per photo:

file,kind,lighting,usable,make,model,serial,manufacture_date,room,surface,damage_type,size_sqft

- kind: nameplate | damage
- lighting: normal | low
- usable: 1 if YOU think a tech should accept this frame, 0 if it should trigger a retake (blurry/dark/bad framing)
- nameplate rows: fill make, model, serial, manufacture_date exactly as printed (leave blank if not legible to a human)
- damage rows: fill room, surface (wall|ceiling|floor|cabinet|other), damage_type (ONLY one of: water stain|sagging|mold|peeling paint|swelling|soft|crack|none), size_sqft (tape measure, area in sq ft)
