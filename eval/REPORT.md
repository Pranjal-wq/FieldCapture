# Eval report

Frames: 14  | nameplates: 12  | low-light: 3

## Accuracy per field

| field | all | normal light | low light | usable frames only |
|---|---|---|---|---|
| make | 100% (6/6) | 100% (4/4) | 100% (2/2) | 100% (5/5) |
| manufacture_date | 100% (4/4) | 100% (2/2) | 100% (2/2) | 100% (4/4) |
| model | 100% (4/4) | 100% (2/2) | 100% (2/2) | 100% (4/4) |
| serial | 25% (1/4) | 0% (0/2) | 50% (1/2) | 25% (1/4) |
| surface | 50% (1/2) | 50% (1/2) | - | 50% (1/2) |

## Confidence calibration

Do scores drop when the answer is wrong? Mean confidence, right vs wrong, and accuracy per confidence bin.

| confidence bin | n | accuracy |
|---|---|---|
| 0.00-0.50 | 0 | - |
| 0.50-0.80 | 0 | - |
| 0.80-0.95 | 7 | 43% (3/7) |
| 0.95-1.00 | 13 | 100% (13/13) |

Mean confidence when right: 0.95; when wrong: 0.89

## Five worst failures (wrong, highest confidence)

| frame | field | predicted | truth | conf | cause (fill in by hand) |
|---|---|---|---|---|---|
| np_lenovo_adapter.jpg | serial | 8SGX21J7553701SG4CT160R | 8SGX21J75537D1SG | 0.90 | Model merged the serial with the adjacent code (`...SG4CT160R`); label also has D vs 0 ambiguity. Truth is my draft label, user to verify. |
| np_samsung_charger.jpg | serial | SC1J710SS/A-E | SC1J7105S/A-E | 0.90 | S read as 5 vs 5/S swap (`SC1J710SS` vs `SC1J7105S`): near-miss characters at conf 0.9. |
| np_lenovo_adapter_low.jpg | serial | 8SSGX21J7553701SG | 8SGX21J75537D1SG | 0.90 | Low light: an extra S inserted and 0/D confusion; confidence not lowered. |
| dm_wall_window_stain.jpg | surface | ceiling | wall | 0.85 | Photo shows the wall/ceiling junction under a window; ambiguous framing, label is arguable. Not a pipeline fault. |

## Reading this report honestly
- Frames: 14 of my own photos (not the 40+ the brief asks for): 6 nameplates, 2 low-light, 3 damage, 3 "no legible plate" negatives. Per-field n is 2-6, so one miss moves a figure by 17-50 points. Treat as a smoke test, not a benchmark.
- Labels were drafted by me from the photos and are NOT yet verified by the user; serial truth in particular may be wrong.
- Headline: make/model/date read correctly (100%, n=4-6); serial 25% (1/4), always at confidence ~0.9, so confidence does not flag it. Hence `serial.needs_review = true` is always set (backend/extract.py).
- Invented text: 3 of 6 frames with no legible plate returned a confident field (a heater label serial, make/model from a socket). Product answer: an unreadable plate yields no priced item only when make AND model are empty, so these still need a human.
- Quality gate and augmented stress results (64 variants, reported separately, not counted as real photos) are in STATUS.md.
