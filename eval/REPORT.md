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
| dm_sink_pipe.jpg | surface | wall | other | 0.99 | Label ambiguity, not a model fault: a drain pipe under a basin is neither wall nor floor; my label `other`, model `wall` at 0.99. The surface vocabulary has no value for fixtures/pipes. |
| np_lenovo_adapter_low.jpg | serial | 8SSGX21J7553701SG | 8SGX21J75537D1SG | 0.95 | Low light: an extra S inserted and 0/D confusion at 0.95. Confidence does not drop on serials. |
| np_lenovo_ideapad_sticker.jpg | model | Ideapad Slim 3 | IdeaPad Slim 3i | 0.95 | Trailing `i` dropped (`Slim 3` vs `Slim 3i`). Also a feature sticker, not a real nameplate, so the 'model' is arguable. |
| np_samsung_charger.jpg | serial | SC1J710SS/A-E | SC1J7105S/A-E | 0.90 | `SC1J710SS` vs label `SC1J7105S`: 5/S swap. The label may be the wrong one (5/S is ambiguous even to me): user to verify on the physical charger. |
| np_samsung_charger_2.jpg | serial | SC1J710SS/A-E | SC1J7105S/A-E | 0.90 | Same serial, same answer from a second angle (`SC1J710SS`): consistent, so the label is the more likely error. Needs the physical charger. |

## Reading this report honestly
- Frames: 25 of my own photos (brief asks for 40+): 9 nameplates incl. 3 low-light, 9 damage incl. 2 low-light (most are `none`/non-water cases, which tests false positives), 6 negatives (no legible plate). Per-field n is 5-9, so one miss moves a figure 11-20 points. Smoke test, not a benchmark.
- Labels were drafted by me and are NOT verified by the user. Damage `size_sqft` is blank everywhere (no tape measure), so size accuracy is unmeasured; only surface and damage_type are scored. The Samsung serial label is probably what is wrong, not the model.
- Headline: make 100% (9), manufacture_date 100% (5), model 86% (6/7), serial 0% (0/5) always at 0.88-0.95 confidence. damage_type 57% (4/7), surface 56% (5/9), several misses being label ambiguity (pipe = `other` vs `wall`).
- Invented text: 3 of 6 no-plate frames returned a confident field (heater label: model/serial/date; socket frames: a make). Serial is always flagged `needs_review` in the record because of this.
- Not included: photos of other people's vehicle plates and a street scene with a person (brief rule: no unpermitted subjects), and 3 product packaging labels (not appliance plates).
- Quality gate and augmented stress results (64 variants, reported separately, not counted as real photos) are in STATUS.md.
