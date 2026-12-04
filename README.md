# FieldCapture

Hands-free field capture on Meta AI glasses (DAT 1.1.0, Android/Kotlin, Mock Device Kit). A tech says
"capture nameplate", "capture damage kitchen north wall" or "note: subfloor soft by the cabinet"; the back office gets one
JSON job record with evidence, per-field confidence and draft line items.

> Tested on both a real Android phone (OnePlus, Android 16) and an emulator, using Meta Mock Device Kit. Not tested on real glasses.
>
> Status: see `STATUS.md` for what is verified on a real phone vs. only unit-tested. Nothing below is claimed beyond that.

## Architecture

```
 glasses (Mock Device Kit video feed)          phone mic (SpeechRecognizer, offline preferred)
          |  DeviceSession/Stream (DAT)                    |
          v                                                v
   CameraViewModel.grabFrame()  <--- FieldCaptureViewModel <--- VoiceCommandParser
          |   (3-frame burst, sharpest wins)        |
          v                                         |-- watchdog: session STOPPED -> new session, backoff, re-stream
   QualityGate (blur/dark/glare/framing)            |-- pause/resume/stop -> DeviceSession.pause/resume/stop
     fail -> spoken retake prompt (max 2, then save flagged low-quality)
     pass -> CaptureQueue (disk, tmp->rename, survives kill)
                          |  flush: network callback + every 10 s + after each capture
                          v
        Uploader --HTTP multipart--> backend/app.py (FastAPI)
                                       quality.py re-check -> extract.py (Gemini vision; Claude via FC_PROVIDER) -> linemap.py (deterministic pricing)
                                       -> jobs/<job_id>.json   (schema/job_record.schema.json)
```

## Setup (Windows, ~10 min after Android Studio is installed)

1. Install Android Studio. Phone: Android 10+, Developer options + USB debugging on, Meta AI app (V292+) installed.
2. JDK 21 + Gradle 8.14.1 (Android Studio's bundled JDK 25 is too new for this Gradle). Unzip both to one folder and set
   `FC_TOOLS` to it (default `C:\Users\pipes\gradle-dl`), e.g. `jdk-21.x` and `gradle-8.14.1` inside.
3. Backend: `pip install -r backend/requirements.txt`, copy `.env.example` to `.env`, set `GEMINI_API_KEY` (free, aistudio.google.com/apikey), then
   `uvicorn backend.app:app --host 0.0.0.0 --port 8000` (default provider: Gemini free tier; `FC_PROVIDER=anthropic` for Claude).
4. App: `.\build-android.ps1 installDebug`, then `adb reverse tcp:8000 tcp:8000` so the phone reaches the laptop backend.
5. Tests: `python -m pytest tests` and `.\build-android.ps1 testDebugUnitTest`.

## Decisions and assumptions

- **Android, not iOS**: development machine is Windows; Xcode needs a Mac.
- **Voice = phone mic** (Android `SpeechRecognizer`, offline preferred). Mock Device Kit documents no mic/HFP path, only a mock Speech service
  that is beta; glasses PCM audio is beta/not production. To revisit on real glasses.
- **LLM extracts, code prices**: line items come from `backend/linemap.py`, never from the model, so a bad vision answer cannot
  invent a quantity. If no size was extracted, no quantity is produced.
- **Confidence**: model-stated, capped at 0.5 when the server-side quality check fails; room/surface spoken by the tech are 1.0.
  Calibration is measured in the eval, not assumed.
- **Product cuts** (tech in gloves, in an attic, no signal): no menus, 64 dp buttons, spoken feedback, one retake instruction at a time,
  max 2 retake prompts then the best frame is saved flagged low-quality (never block the tech), notes work with no camera at all,
  uploads never block capture.

## Run it with no phone (emulator)

Whole loop works on an Android emulator: `adb reverse tcp:8000 tcp:<backend port>`, install, open the Mock Device Kit sheet
(bug button), Enable, Pair, Power/Donned on, camera source "Video file" (H.265, `tools/to_hevc.ps1`) **and** "Select image"
(the mock's `capturePhoto()` uses the chosen still, not the video). START WALK, then type commands in the debug box.
Details and traps: `docs/RESEARCH_MEMO.md`, `STATUS.md`.

## Results so far (details: `eval/REPORT.md`, `STATUS.md`, `docs/RESEARCH_MEMO.md`)

- Test photos (my own, 42 files, resized to 1600 px long side; backend downsizes to 1024 anyway): `data/raw/`, labels in `data/labels/labels.csv`.
- Demo video (silent screen capture of the emulator walk with captions, 4:10): `demo/FieldCapture_demo_silent.mp4`. Its job record is `samples/job-20261204-113424.json` (capture 2 shows `retakes=1`).
- Sample job records from emulator walks with my own photos: `samples/` (4 jobs; one shows "Too dark" -> retake -> saved).
- Eval on **40 own photos** (small, and noisy: two runs of the same photos differ): make 88-94%, date 100% (8), model 70% (7/10), **serial 14-43% (1/7 and 3/7) at conf ~0.9**, damage_type 33-67%, surface 64% (7/11). A prompt tweak for serials did not give a reliable gain (within run-to-run noise). Quality gate is conservative in low light: it disagrees with my usable label on 19/40 (see `eval/REPORT.md`). Labels checked by the owner; size_sqft unmeasured.
- Consequences built in: serial is always `needs_review`; an unreadable answer yields no priced item; an empty model answer is retried once.
- Separate stress set (64 degraded variants of my photos, NOT counted as real) and 5 external screenshots: see STATUS.md.

## What is and is not verified

- Verified on emulator and a real phone: pair/session/stream, quality gate with spoken retake, queue -> upload -> extraction -> job record, offline queue drain, pause/resume, end walk.
- Verified only as logic (unit test): reconnect decisions and backoff. The mock cannot drop the link, so the reconnect is not tested against glasses.
- Not verified: real glasses, glasses microphone, real ASR error rate, accuracy at benchmark size (40 labelled photos, labels owner-verified).
- Gate parity: the app's downscale used to inflate blur scores 3-14x vs the server (a smeared plate passed); fixed and re-measured on the emulator (33 vs 35 on that frame). Known gate gaps: some far frames can pass; dim-but-readable plates are rejected. Thresholds are not retuned until more real photos exist.

## Known limits

- Android `SpeechRecognizer` plays a start beep each cycle and offline recognition needs the language pack downloaded.
- Quality thresholds are measured on the first 8 real frames, not the 40-frame set yet (`eval/tune_quality.py` replaces them once that set exists). Blur must be at least 120 and the 95th-percentile brightness at least 170. Mean brightness is a poor darkness check because the phone auto-exposes. Kotlin and Python now agree within ~15% on sharp frames after the downscale fix.
- Cleartext HTTP to the laptop is enabled for the demo; use HTTPS for anything real.

## What I cut, and what two more weeks would add

Cut: iOS, glasses-mic voice, a review UI for `needs_review` items, accounts and auth, multi-job sync, a pricing source beyond the 13-code catalog.
Next, in order: (1) real-glasses test of reconnect and mic; (2) the 40-frame labelled eval and threshold tuning on it; (3) HTTPS and an auth token; (4) a small web view for the back office to confirm low-confidence items; (5) per-surface damage sizing with a reference object in frame instead of the model guessing square feet (size confidence is 0.2 today for exactly this reason).

## Tools used

Claude Code (Sonnet 5.5) wrote most of the code under my direction; I review and run everything.
