# FieldCapture

Hands-free field capture on Meta AI glasses (DAT 1.1.0, Android/Kotlin, Mock Device Kit). A tech says
"capture nameplate", "capture damage kitchen north wall" or "note: subfloor soft by the cabinet"; the back office gets one
JSON job record with evidence, per-field confidence and draft line items.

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
                                       quality.py re-check -> extract.py (Claude vision) -> linemap.py (deterministic pricing)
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

## Known limits (so far)

- Android `SpeechRecognizer` plays a start beep each cycle and offline recognition needs the language pack downloaded.
- Quality thresholds are measured on the first 8 real frames, not the 40-frame set yet (`eval/tune_quality.py` still replaces them once that set exists). Blur must be at least 120 and the 95th-percentile brightness at least 170. Mean brightness is a poor darkness check because the phone auto-exposes. Kotlin and Python resize differently, so scores differ slightly.
- Not yet verified on a phone: Mock Device Kit feed, session reconnect, speech. See STATUS.md.

## Tools used

Claude Code (Sonnet 5.5) wrote most of the code under my direction; I review and run everything.
