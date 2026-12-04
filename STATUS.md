# STATUS (update honestly)

| Piece | State |
|---|---|
| Sample app builds, FieldCapture code compiles | verified (gradle) |
| Voice parser, quality gate, queue unit tests | pass (JVM) |
| Backend API (note, idempotency, id validation, low-quality cap) | pass (pytest, vision call stubbed) |
| Vision extraction (Gemini) | verified on synthetic plates + 8 real phone frames; NOT on a real nameplate set |
| Mock Device Kit feed -> grabFrame -> quality -> queue -> upload -> job record | verified on emulator AND on a real phone (nameplate, damage, note) |
| Session disconnect/reconnect watchdog | NOT run on a phone yet |
| Speech (phone mic) | real phone only (1 misheard word seen); emulator uses typed commands |
| Eval (40+ frames) / threshold tuning | blocked on footage + labels |

## Emulator experiment (2026-12-02)
- App installs and launches on Android 37 emulator; Bluetooth permission prompt shows; after that the window rendered black (GPU/emulator issue, not diagnosed).
- SDK logs `Failed to read metadata from manifest: APPLICATION_ID/CLIENT_TOKEN` with value 0 (literal and @string). Unknown if benign in Developer Mode; re-check on a real phone.

## Phone check (2026-12-02)
- vivo 1723 (V9), Android 9 / API 28: NOT usable. Build with minSdk 28 fails: `mwdat-camera:1.1.0` declares minSdk 29. (The sample app uses 31; the SDK itself needs only 29 = Android 10.) Need Android 10+ (12+ for the unmodified sample).
- FIXED on first real-phone run (OnePlus CPH2619, Android 16): app crashed when Mock Device Kit was enabled, because the offline-queue NetworkCallback needs ACCESS_NETWORK_STATE (missing from manifest). Not reproducible on the emulator, which never reached that path.
- FIRST REAL VOICE RESULT: Android SpeechRecognizer heard "capture naeplate" for "capture nameplate". Parser now accepts 1-2 edits on command words (VoiceCommandParser.near). Real ASR error rate still to be measured.
- First phone run: Mock Device Kit pair/power/don/unfold -> session STARTED -> stream shows phone camera as glasses feed. Verified by screenshot.
- FIRST END-TO-END ON REAL PHONE (OnePlus CPH2619, Android 16, Mock Device Kit, phone camera as feed): voice/typed command -> frame -> quality gate -> queue -> upload -> Gemini -> job record. Frames were NOT nameplates (a snack box, a product label): model returned None/0.0 for unreadable serial/date (no hallucination).
- Upload was silently failing: Android blocks cleartext http by default. Fixed with usesCleartextTraffic (demo shortcut) + upload error shown in the panel. Queue kept both captures through the failure and drained after the fix (nothing lost).
- Real-frame quality scores seen so far: blur 164-675, luma 116-133, framing 0.38-0.55 on the readable plates. Two unreadable captures still said "Nameplate saved": motion blur scored blur 47, and a finger-blocked / too-far plate scored blur 83. Mean luma never dropped below 80 (phone auto-exposure), so the old "too dark" cutoff of 45 could not fire. Thresholds raised from those 8 frames: blur >= 120, and 95th-percentile luma >= 170. Screen now shows the two scores; speech still says only the one retake instruction.

## Emulator run with no phone (2026-12-03, Android 37 emulator, Mock Device Kit, `-gpu swiftshader_indirect`, emulator webcam as "Back camera")
- Verified on emulator: pair/power/don/unfold -> session STARTED -> stream -> START WALK -> typed `capture nameplate` -> gate caught a dark frame (blur 12, bright 30, "Too dark") -> 2 retake prompts -> 3rd attempt saved flagged low-quality -> queue drained -> job record written. Typed `note: subfloor soft by the cabinet` -> tag soft_material -> SUBFLR-RR-SF item, qty null, needs_review.
- BUG FOUND (stale server, not code): job showed "Appliance None None documented" (cost 95) for an unreadable plate. The linemap skip rule was already fixed, but uvicorn had been started before that edit and has no `--reload`. After restart an unreadable plate yields no line item. Restart the backend after any backend edit.
- NOT verifiable with the mock: toggling Power off in the Mock Device Kit sheet did not change the session state (app still STARTED/streaming 20 s later, no "Glasses lost" prompt), so the reconnect watchdog is still UNTESTED. The mock has no way to simulate a drop; needs real glasses, or a unit test with a faked camera state.
- Emulator `adb input tap` works (unlike the OnePlus).

## Full e2e on the emulator (2026-12-03, continued)
Setup: HEVC test video (4 x 20 s: sharp plate, blurred plate, damage, dark plate; built from `data/synthetic` with ffmpeg libx265, 720x1280) pushed to the emulator and chosen as Mock Device Kit "Video file". Verified:
- HEVC mp4 -> mock glasses stream -> app preview. Works (this also validates `tools/to_hevc.ps1`-style encoding).
- Nameplate: gate passed, all 4 fields read at confidence 1.0, `APPL-INSPECT-EA` priced 95.00, needs_review false.
- Damage: spoken room/surface 1.0; synthetic stain (no texture) correctly flagged blurry twice, then saved low-quality; `damage_type` 0.5 (capped), size 0.2; items `DRY-RR-SF` + `PAINT-SF`, both needs_review true.
- Offline queue: backend killed -> note saved, queue 1, visible upload error; backend restarted -> queue drained by itself in <15 s, nothing lost.
- PAUSE: SDK session PAUSED, stream stops; notes still saved and uploaded while paused; RESUME restores the stream. END WALK: session stopped, mic off, queue 0.
Findings worth the memo:
- Mock `capturePhoto()` returns the separately chosen "Select image" photo, NOT a frame of the video feed. With no image set, `grabFrame` returned an all-black frame (blur 0, bright 0) and the gate said "Too dark" while the preview showed a bright plate. So the gate was right about the pixels it got; the test setup was wrong. For video-source tests set both the video and the capture image.
- Mock sheet quirks: state resets on app restart (re-enable, re-pair); the Unfolded toggle logs "Folding"; toggles can show stale state until the sheet is reopened.
- Kotlin and Python gate scores differ on the same image (blur 3885 vs 2439 on a synthetic plate; p95 192 vs 194) because the downscale filters differ. Both sides pass/fail the same way here, but the thresholds are not interchangeable: tune on one and port with a margin. Parity on real frames still unmeasured.
- Backend has no `--reload`: after editing backend code a stale server kept an old bug alive for hours. Restart it.
STILL NOT VERIFIED: reconnect watchdog (mock cannot drop the link), real glasses mic, real-frame eval (needs the user's own labelled photos).

## Augmented stress run (2026-12-03): 64 degraded variants of the user's own photos (data/aug, NOT headline numbers)
`python -m eval.augment` -> `FC_DATA=data/aug python -m eval.run_eval` -> `python -m eval.by_variant`. Truth is copied from the original; a variant's `usable` is a RULE (text legible?), so this set stresses the pipeline but is circular for tuning. Real-set numbers stay separate.
- Gate vs variants: heavy blur 7/7 caught, very dark 5/5, "far" 5/7, motion smear 4/7. MISSED: 3 motion and 2 far frames, which extracted at 0.16 and 0.32. The gate also cannot see "nothing to read in frame" (sharp photo of a socket, poster, wall: gate ok, `usable` 0).
- Gate false alarms: dimmed (x0.3) variants all flagged too_dark although extraction on them was as good as on rotated ones (0.64). Same on REAL photos: both low-light plates that Gemini and a human can read (p95 67-82, mean luma 19-30) are rejected. Mean-luma and p95 cutoffs came from 8 frames where the unreadable ones were blur/occlusion, not darkness, so p95 170 over-rejects dim-but-readable. Needs more real low-light photos; `tune_quality.py` now sweeps `highlight_min` too (it was missing and its Kotlin snippet omitted it).
- Extraction on variants: make 0.77, model 0.32, date 0.29, serial 0.09. Serial and model are near-miss character errors at high confidence (EP-TA50IWE -> EP-TA50UWE / WE / MBE, conf 0.95-0.98). Mean confidence when wrong is 0.36-0.47 vs 0.9 when right, so confidence helps on average but the worst errors are confident.
- Feeding Gemini 2048 px instead of 1024 px did NOT fix serial on the real set (n=4, noise): resolution is not the cause. `FC_MAXSIDE` env var added to repeat it.
- rot180 0.58, rot90 0.68: rotation is survivable; one rot180 Lenovo returned the part number as the model.
- Mild blur (radius 3 at 1600 px) already costs half the accuracy (0.42), so "hold still" matters more than the rule label assumed.
- Product implication: treat serial (and model) as needs_review unless a human confirms; a QR/barcode read on the label would be the real fix (Lenovo plate has one).

## Emulator walks with the user's own photos (2026-12-03) -> `samples/`
Three scripted walks (typed commands, Mock Device Kit video + chosen still = own photos, Gemini backend). Records: `samples/job-20261203-131543.json` (Lenovo plate + wall mold + 3 priced items), `-131810.json` (dark Samsung plate -> "Too dark. Turn on a light or step closer." -> retake with sharp photo saved, retakes=1, then kitchen floor + note -> SUBFLR item qty null needs_review), `-132148.json` (Apple charger + bedroom wall + note). Evidence images are in `jobs/img/` (own photos; only the ones the 3 sample records reference are committed).
- Failure caught and recovered on camera-less hardware: Job 2, the demo moment. Gate scores: dark Samsung blur 338 / bright 69 (rejected), retake blur 13526 / bright 210 (saved).
- Gate MISS: a motion-blurred Lenovo photo (blur 503, bright 181) passed the gate and was saved; extraction then returned all fields null (record discarded from samples). Same finding as the augmented set: the Laplacian score is too high for rotated/smeared text.
- Extraction gap: Job 3's wall photo returned only the spoken room/surface (no damage_type / size_sqft) -> no line item. The model answered, the parser kept nothing; it is the same photo that gave "mold, 1.5 sqft" in Job 1, so damage output is not stable run to run. Needs a retry-on-empty or a schema-forced response.
- Lenovo serial came back as `8SGX21J7553701SG4CT160R` (conf 0.9): serial + a neighbouring code merged and "1" vs "I" style ambiguity; check against `data/labels/labels.csv`.
- Mock quirk: the live preview is the video, the capture is the still, so the screen can show a different object than the one captured.

## Kotlin/Python gate parity - measured and fixed (2026-12-03)
- Measured on the same real frames: the app showed blur 11047 / 13526 / 691 / 1732 where the server (PIL) got 2499 / 3646 / 237 / 533, i.e. Kotlin read 3-14x sharper. Cause: one big bilinear downscale (4K -> 320 px) aliases and inflates the Laplacian variance. Consequence: a smeared Lenovo plate that the server scored 35 (below the 120 cutoff) scored 503 on the app and was saved as good.
- Fix: `FieldCaptureViewModel.assess` now halves repeatedly (a 2x2 average, like PIL) before the final resize. Re-measured on the emulator: the smeared frame now scores 33 on the app (server 35) and the app says "Blurry. Hold still."; the sharp Lenovo scores 2171 (server 2499). Brightness already matched.
- Remaining difference is ~13% on sharp frames, so thresholds are now comparable between the two, but still tuned on few frames.
- This closes the "gate miss" on that frame; the other gate findings (far frames, dim-but-readable plates) are unchanged.

## Final regression run (2026-12-03, fresh emulator boot, after the gate and extraction fixes)
- Fresh `git clone` -> `build-android.ps1 testDebugUnitTest assembleDebug`: BUILD SUCCESSFUL, Kotlin unit tests pass; Python `pytest tests`: 11 passed.
- Emulator after a reboot, Mock Device Kit re-set up from scratch: nameplate saved (app blur 2171 / bright 219, server 2499), serial flagged `needs_review: true` in the record, note saved, PAUSE -> note while paused saved and uploaded -> RESUME restored "Listening", backend killed -> note saved, queue 1, visible upload error -> backend restarted -> queue drained to 0 by itself, END WALK. Record: 1 nameplate + 3 notes, 2 line items (`APPL-INSPECT-EA` ok, `SUBFLR-RR-SF` qty null needs_review).
- Note: the emulator froze once on a Google splash screen mid-session; a reboot fixed it. It cost the mock state (re-enable, re-pair) as documented.
- Still NOT tested: reconnect on real glasses, glasses mic, real voice error rate, benchmark-size eval.

## 40-photo eval (final)
15 more own photos labelled (48.jpg dropped, byte-identical to 47). Eval rerun: make 88%, date 100%, model 70%, serial 14% (1/7), damage_type 67%, surface 64%. Quality gate disagrees with my `usable` label on 19/40 (conservative in low light); not retuned, needs verified labels. Details in eval/REPORT.md. Tests: 11 pass.

## Voice (what is and is not covered)
Real phone, earlier session: one real-ASR result recorded ("capture naeplate", fixed by 1-2 edit tolerance). Added `voiceTolerantOfAsrVariants` unit test: plurals/tense/spacing/case variants accepted, look-alike noise ("picture nameplate", "capture the plate", bare "damage") rejected; JVM tests pass. These variants are simulated, not measured. A real error rate still needs ~30 spoken commands on a phone (not done; no phone available now).

Labels owner-verified 2026-12-04 (no changes needed).

## Demo video (2026-12-04)
Recorded with adb screenrecord on the emulator (tools/emu.py drives it via uiautomator; typed commands, no voice), 1.6x speed with captions, 4:10, silent. Shows: good plate saved, dark photo -> Too dark (not saved), sharp retake saved (retakes=1), damage + note, offline queue, pause/resume/end, Upload now. Finding while recording: the first Upload now after a backend restart failed once (stale connection), the second drained the queue; the Mock Device Kit only starts a session when Donned and Unfolded are both ON.

## Serial experiment (2026-12-04)
Tried bigger images (1600 px): serial 3/14 vs 3/14, no gain. Added a serial-copy sentence to the nameplate prompt and reran all 40 photos: serial 3/7 (was 1/7), make 94%, but damage_type fell 6/9 -> 3/9 although the damage prompt is unchanged. Same photo flips both ways, so the gain is noise. Reported as ranges (serial 14-43%, damage_type 33-67%) in README and eval/REPORT.md.
