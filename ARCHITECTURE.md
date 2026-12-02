# How the code works (read this before the live session)

## One command, start to finish: "capture damage kitchen north wall"

| # | Where | What happens |
|---|---|---|
| 1 | `fieldcapture/PhoneSpeech.kt` | Android `SpeechRecognizer` (phone mic) returns the final text, restarts itself. Real speech and the debug text box both call `onTranscript(text)`. |
| 2 | `fieldcapture/VoiceCommand.kt` | `VoiceCommandParser.parse` -> `Damage(room="kitchen", surface="north wall")`. Anything not starting with "capture" / "note" returns `null`, so room chatter never triggers a capture. |
| 3 | `fieldcapture/FieldCaptureViewModel.kt` `onTranscript` | `when` on the command type. Notes go straight to the queue. Nameplate/damage call `capture()`. A mutex means two commands never race. |
| 4 | `camera/CameraViewModel.grabFrame()` | One still from the live DAT stream (`stream.capturePhoto()`). `grabBest()` takes up to 3 frames 250 ms apart and keeps the sharpest, stopping early on the first that passes. |
| 5 | `fieldcapture/QualityGate.kt` | Blur (Laplacian variance), brightness, glare, framing on a 320 px grayscale copy. Fail -> one spoken instruction ("Too dark...") and nothing is saved. After 2 prompts for the same target, the best frame is saved flagged low-quality so the tech is never stuck. |
| 6 | `fieldcapture/CaptureQueue.kt` | Frame + meta written to `filesDir/queue/<id>.jpg/.json`. The `.json` is renamed into place last, so a killed app never leaves a half item. |
| 7 | `fieldcapture/Uploader.kt` | Multipart POST to `/capture`. `200` -> done. `4xx` -> `REJECTED`, the item is moved to `queue/dead/` (kept, never deleted). Network error / 5xx / 429 / 408 -> `RETRY`, stays queued and order is kept. |
| 8 | `backend/app.py` `/capture` | Validates ids (they become filenames), ignores a duplicate `capture_id` (the phone may resend after a lost response), re-runs `quality.assess`, calls `extract.extract`. Low-quality frames cap every confidence at 0.5. The tech's spoken room/surface win (confidence 1.0). |
| 9 | `backend/extract.py` | One vision call (Gemini by default, Claude if `FC_PROVIDER=anthropic`), JSON out, `{field: {value, confidence}}`. Retries 429/503 with backoff. Notes use no model: `note_fields` is plain code. |
| 10 | `backend/linemap.py` | Deterministic mapping to line-item codes (`schema/line_items.json`). The model never prices. No size -> no quantity. Confidence < 0.5 or unknown quantity -> `needs_review: true`. |
| 11 | `jobs/<job_id>.json` | The job record, shaped by `schema/job_record.schema.json`. |

## Connection handling (`FieldCaptureViewModel.watchConnection`)
The DAT SDK has no "disconnected" event: you see the session go `STOPPED`, and a stopped session cannot be restarted.
So the watchdog (1 s tick) sees `STOPPED/IDLE`, speaks "Glasses disconnected", waits 1,2,4,8,15 s (capped), creates a
**new** session via `CameraViewModel.startSession()`, then re-opens the stream when the session reaches `STARTED`.
Pause/resume call `DeviceSession.pause()/resume()`. END WALK calls `endSession()`.

## Add a fourth voice command (example: "capture moisture reading 18 percent under the sink")

1. **Parser** - `VoiceCommand.kt`: add `data class Moisture(val value: Double, val location: String?) : VoiceCommand`, and in
   `parse` handle `words[1] == "moisture"`: find the first number after `reading`, rest is the location.
   Add a case to `FieldCaptureTest.voice()` first.
2. **Controller** - `FieldCaptureViewModel.onTranscript`: add the `is VoiceCommand.Moisture ->` branch. It needs no camera:
   call `enqueue("moisture", null, null, "<value>|<location>", null, 0)` (reuse the `text` form field), then `say("Moisture saved")`.
   If it needs a photo, copy the `capture()` path instead.
3. **Backend** - `backend/app.py`: add `"moisture"` to the allowed `kind` tuple. In `backend/extract.py` add a `moisture_fields(text)`
   parser (value, unit, location, each with confidence) and call it like `note_fields`.
4. **Line items** - `backend/linemap.py`: map a high reading to `DEHU-DAY` / `AIRMOVER-DAY` with `needs_review`. Add the code to
   `schema/line_items.json` if a new one is needed.
5. **Schema** - `schema/job_record.schema.json`: add `"moisture"` to the `kind` enum.
6. **Tests** - parser test (Kotlin), one `tests/test_core.py` case for the mapping, and one `tests/test_api.py` upload case.
7. Run `python -m pytest tests` and `.\build-android.ps1 testDebugUnitTest`.

## Where to look when something breaks
| Symptom | First place |
|---|---|
| Nothing happens when I speak | `PhoneSpeech` (permission? recognizer available?), then `VoiceCommandParser` returning `null` |
| Always asks for a retake | thresholds: `eval/thresholds.json` / `backend/quality.py` / `QualityThresholds` in Kotlin (keep them equal) |
| Capture saved but never arrives | `queue/` still has the file? -> `Uploader` result, server URL in the debug box, `adb reverse tcp:8000 tcp:8000` |
| 500 from `/capture` | usually the vision call: key in `.env`, model name (`python -m eval.list_models`) |
| Wrong line item | `backend/linemap.py` only: the model never chooses codes |
