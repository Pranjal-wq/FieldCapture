# STATUS (update honestly)

| Piece | State |
|---|---|
| Sample app builds, FieldCapture code compiles | verified (gradle) |
| Voice parser, quality gate, queue unit tests | pass (JVM) |
| Backend API (note, idempotency, id validation, low-quality cap) | pass (pytest, vision call stubbed) |
| Claude vision extraction | NOT run yet (needs API key + frames) |
| Mock Device Kit feed -> grabFrame -> quality -> queue -> upload | NOT run on a phone yet |
| Session disconnect/reconnect watchdog | NOT run on a phone yet |
| Speech (phone mic) | NOT run yet |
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
