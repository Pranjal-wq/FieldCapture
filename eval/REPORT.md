# Eval report

Frames: 40  | nameplates: 29  | low-light: 13

## Accuracy per field

| field | all | normal light | low light | usable frames only |
|---|---|---|---|---|
| damage_type | 33% (3/9) | 33% (2/6) | 33% (1/3) | 33% (3/9) |
| make | 94% (16/17) | 100% (10/10) | 86% (6/7) | 94% (15/16) |
| manufacture_date | 100% (8/8) | 100% (4/4) | 100% (4/4) | 100% (8/8) |
| model | 70% (7/10) | 83% (5/6) | 50% (2/4) | 70% (7/10) |
| serial | 43% (3/7) | 25% (1/4) | 67% (2/3) | 43% (3/7) |
| surface | 64% (7/11) | 62% (5/8) | 67% (2/3) | 64% (7/11) |

## Confidence calibration

Do scores drop when the answer is wrong? Mean confidence, right vs wrong, and accuracy per confidence bin.

| confidence bin | n | accuracy |
|---|---|---|
| 0.00-0.50 | 4 | 0% (0/4) |
| 0.50-0.80 | 10 | 70% (7/10) |
| 0.80-0.95 | 21 | 62% (13/21) |
| 0.95-1.00 | 27 | 89% (24/27) |

Mean confidence when right: 0.90; when wrong: 0.64

## Five worst failures (wrong, highest confidence)

| frame | field | predicted | truth | conf | cause (fill in by hand) |
|---|---|---|---|---|---|
| np_samsung_charger_low.jpg | serial | SC1J710SS/A-E | SC1J7105S/A-E | 0.95 | Drops the 5 (`710SS`). The same photo was read correctly in the other run, so it is run-to-run noise on a 5/S character, not a fixed blind spot. |
| dm_sink_rim.jpg | damage_type | mold | crack | 0.95 | Damage prompt unchanged between runs; the other run said `crack`. Small dark rim: genuinely ambiguous, and the model flips. |
| np_pillow_label_low.jpg | make | Monte Carlo Fashions Ltd. | Monte Carlo | 0.95 | Returns the full company name from the label; my truth is the short brand. A scoring-strictness issue more than an error. |
| np_lenovo_adapter.jpg | serial | 8SSGX21J7553701SG | 8SGX21J75537D1SG | 0.92 | Extra S inserted and D read as 0 at 0.92 confidence. Confidence does not drop on serials. |
| dm_sink_pipe.jpg | surface | wall | other | 0.90 | Label ambiguity: a drain pipe under a basin is neither wall nor floor; the surface vocabulary has no value for fixtures/pipes. |

## Reading this report honestly
- 40 own photos (29 nameplate frames, 13 low-light). Per-field n is 7-17, so one flip moves a figure 6-14 points. Not a benchmark.
- Labels were drafted by the assistant and then checked against the physical items and photos by the owner (all confirmed, 2026-12-04). Damage `size_sqft` is blank (no tape measure), so size accuracy is unmeasured.
- **Run-to-run variance is large.** I ran the same 40 photos twice. Run 1 (original prompt): serial 14% (1/7), damage_type 67% (6/9), make 88%, model 70%. Run 2 (this report; the nameplate prompt gained one sentence telling the model to copy the serial character by character and double-check 5/S, 0/O/D): serial 43% (3/7), damage_type 33% (3/9), make 94%, model 70%. The damage prompt did not change, yet damage_type moved 67% -> 33%, and on the same photo serial flipped both ways (one frame went right->wrong, three wrong->right). So the serial gain is within noise and I do not claim the prompt fixed it. Treat serial as 14-43% and damage_type as 33-67%.
- A separate test with larger images (1600 px instead of 1024) did not help serial (3/14 reads in both).
- Serial misses are near-miss characters (5/S, 0/D), often at 0.9+ confidence, so serial is always flagged `needs_review`.
- Invented text on some frames with no legible plate (see the earlier run: 3 of 11).
- Quality gate vs my `usable` label: they disagree on 19 of 40 photos. 4 no-plate frames pass the gate (it checks image quality, not content), and 15 photos I labelled usable are rejected (mostly `too_dark` luma<45 or blur<120 in low light). The gate is conservative in low light. Not retuned.
- Frames of other people's vehicle plates and a street scene with a person were excluded (brief rule). One duplicate upload dropped.
