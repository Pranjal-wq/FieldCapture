# Eval report

Frames: 40  | nameplates: 29  | low-light: 13

## Accuracy per field

| field | all | normal light | low light | usable frames only |
|---|---|---|---|---|
| damage_type | 67% (6/9) | 67% (4/6) | 67% (2/3) | 67% (6/9) |
| make | 88% (15/17) | 100% (10/10) | 71% (5/7) | 88% (14/16) |
| manufacture_date | 100% (8/8) | 100% (4/4) | 100% (4/4) | 100% (8/8) |
| model | 70% (7/10) | 67% (4/6) | 75% (3/4) | 70% (7/10) |
| serial | 14% (1/7) | 0% (0/4) | 33% (1/3) | 14% (1/7) |
| surface | 64% (7/11) | 50% (4/8) | 100% (3/3) | 64% (7/11) |

## Confidence calibration

Do scores drop when the answer is wrong? Mean confidence, right vs wrong, and accuracy per confidence bin.

| confidence bin | n | accuracy |
|---|---|---|
| 0.00-0.50 | 2 | 0% (0/2) |
| 0.50-0.80 | 8 | 62% (5/8) |
| 0.80-0.95 | 26 | 58% (15/26) |
| 0.95-1.00 | 26 | 92% (24/26) |

Mean confidence when right: 0.90; when wrong: 0.74

## Five worst failures (wrong, highest confidence)

| frame | field | predicted | truth | conf | cause (fill in by hand) |
|---|---|---|---|---|---|
| np_samsung_charger.jpg | serial | SC1J710SS/A-E | SC1J7105S/A-E | 0.95 | 5/S swap: the model drops the 5 (`SC1J710SS`). Label confirmed on the physical charger (`SC1J7105S`), so this is a real model error at 0.95 confidence. |
| np_lenovo_ideapad_sticker.jpg | model | IdeaPad Slim 3 | IdeaPad Slim 3i | 0.95 | Trailing `i` dropped. Also a feature sticker, not a real nameplate. |
| dm_wall_window_stain.jpg | surface | ceiling | wall | 0.90 | Stain sits where wall meets ceiling; label vs model is arguable, not a clear model fault. |
| np_lenovo_adapter_low.jpg | serial | 8SSGX21J7553701SG | 8SGX21J75537D1SG | 0.90 | Low light: extra S and 0/D confusion; confidence stays high on serials. |
| np_samsung_charger_2.jpg | serial | SC1J710SS/A-E | SC1J7105S/A-E | 0.90 | Same wrong answer from a second angle; the label was confirmed on the physical charger, so this is a systematic 5/S confusion, not noise. |

## Reading this report honestly
- 40 own photos (29 nameplate frames, 13 low-light). Per-field n is 7-17, so one miss moves a figure 6-14 points. Better than the earlier 25, still not a benchmark.
- Labels are my drafts, NOT verified by the user. Damage `size_sqft` is blank (no tape measure), so size accuracy is unmeasured. The Samsung serial was confirmed on the physical charger. The 15 newest rows (Samsung/Lenovo/Joyo/pillow/damage) were labelled from the photos only.
- Headline: make 88%, manufacture_date 100%, model 70%, serial 14% (1/7) at conf 0.90-0.95, damage_type 67% (6/9), surface 64% (7/11). Serial misses are near-miss characters (5/S, 0/D), always flagged `needs_review`.
- Invented text on 3 of 11 frames with no legible plate, including a blurred IdeaPad sticker.
- Quality gate vs my `usable` label: they disagree on 19 of 40 photos. 4 no-plate/negative frames pass the gate (it checks image quality, not content), and 15 photos I labelled usable are rejected (mostly `too_dark` luma<45 or blur<120 in low light, e.g. a pillow label read by the model at luma 54). The gate is conservative on low light. Not retuned in this pass: fixing it needs verified labels and a Kotlin/Python threshold sync.
- Frames of other people's vehicle plates and a street scene with a person were excluded (brief rule). One duplicate upload dropped.
