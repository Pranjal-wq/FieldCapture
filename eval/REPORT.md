# Eval report

Frames: 25  | nameplates: 16  | low-light: 6

## Accuracy per field

| field | all | normal light | low light | usable frames only |
|---|---|---|---|---|
| damage_type | 57% (4/7) | 60% (3/5) | 50% (1/2) | 57% (4/7) |
| make | 100% (9/9) | 100% (6/6) | 100% (3/3) | 100% (8/8) |
| manufacture_date | 100% (5/5) | 100% (3/3) | 100% (2/2) | 100% (5/5) |
| model | 86% (6/7) | 80% (4/5) | 100% (2/2) | 86% (6/7) |
| serial | 0% (0/5) | 0% (0/3) | 0% (0/2) | 0% (0/5) |
| surface | 56% (5/9) | 43% (3/7) | 100% (2/2) | 56% (5/9) |

## Confidence calibration

Do scores drop when the answer is wrong? Mean confidence, right vs wrong, and accuracy per confidence bin.

| confidence bin | n | accuracy |
|---|---|---|
| 0.00-0.50 | 0 | - |
| 0.50-0.80 | 4 | 25% (1/4) |
| 0.80-0.95 | 16 | 56% (9/16) |
| 0.95-1.00 | 22 | 86% (19/22) |

Mean confidence when right: 0.93; when wrong: 0.82

## Five worst failures (wrong, highest confidence)

| frame | field | predicted | truth | conf | cause (fill in by hand) |
|---|---|---|---|---|---|
| dm_sink_pipe.jpg | surface | wall | other | 0.99 | TODO |
| np_lenovo_adapter_low.jpg | serial | 8SSGX21J7553701SG | 8SGX21J75537D1SG | 0.95 | TODO |
| np_lenovo_ideapad_sticker.jpg | model | Ideapad Slim 3 | IdeaPad Slim 3i | 0.95 | TODO |
| np_samsung_charger.jpg | serial | SC1J710SS/A-E | SC1J7105S/A-E | 0.90 | TODO |
| np_samsung_charger_2.jpg | serial | SC1J710SS/A-E | SC1J7105S/A-E | 0.90 | TODO |
