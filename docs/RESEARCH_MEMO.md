# Research memo: building hands-free capture on Meta DAT 1.1 (Mock Device Kit)

Scope: what I learned by building FieldCapture, not a restatement of the docs. Every item says how I know it. "Verified" means I saw it run (emulator or a real Android 16 phone with Mock Device Kit); "not verified" means I did not.

## What the SDK gave me, and where it surprised me

1. **minSdk is 29 for the library, 31 for the sample.** `mwdat-camera:1.1.0` declares minSdk 29, so Android 10 is enough. The sample's own 31 is a sample choice. A vivo V9 (Android 9) failed at build time on the manifest merger, which is how I found it. Verified.
2. **There is no "disconnected" event.** The signals are the session state (`STOPPED`/`IDLE`) and the stream stopping. A stopped session cannot be restarted: you build a new one. So recovery is a watchdog that polls state once a second, creates a new session with exponential backoff (1, 2, 4, 8, 15 s cap) and re-opens the stream. The decision rule is a pure function with unit tests (`recoveryAction`). **Not verified end to end**: see item 4.
3. **Pause and resume are real and cheap.** `DeviceSession.pause()` took the session to `PAUSED` and stopped the stream (checked 3 s later; I did not time it); `resume()` restored it with no new session. Notes kept working while paused (no camera needed). Verified on the emulator.
4. **The Mock Device Kit cannot simulate a dropped link.** Turning mock Power off did not change the session state: still `STARTED` and streaming 20 s later. Anyone testing reconnect needs real glasses or a faked state, so I tested the logic, not the integration. This is the largest gap in my testing.
5. **Mock `capturePhoto()` is not a frame of the mock video.** With "Video file" as the camera source and no "Select image" chosen, `capturePhoto()` returned an all-black frame while the preview showed a bright plate. The quality gate correctly reported "too dark" for the pixels it was given. The mock keeps a stream source and a still-photo source separately, so test with both set. Verified.
6. **The mock's mic is undocumented and the Speech service is beta**, so I used the phone microphone (`SpeechRecognizer`) for commands. This is a product risk, not just a test shortcut: on real glasses the wearer's mouth is far from the phone in a pocket. Not verified on real glasses.
7. **Mock state is fragile.** It resets when the app restarts (re-enable, re-pair). The "Unfolded" toggle logs "Folding", and the toggles can show stale state until the sheet is reopened. Cost me several confusing minutes; harmless once known.
8. **HEVC video for the mock feed.** Must be H.265 mp4. The docs give a macOS-only encoder; `libx265` via ffmpeg on Windows worked on the first try (720x1280, no audio). Verified on the emulator.
9. **A manifest warning that looks scary.** The SDK logs `Failed to read metadata from manifest: APPLICATION_ID/CLIENT_TOKEN` in Developer Mode with the value "0", yet sessions start and stream. I treat it as benign but have no documentation that says so.

## What was not the SDK but cost time

- **Android platform gotchas, hit on the first real phone run.** The app crashed because a network callback needs `ACCESS_NETWORK_STATE` (the sample does not declare it). Uploads then failed silently because Android blocks cleartext HTTP by default; the retry hid it until I showed the last error in the panel. Lesson: a retry loop must surface its last error.
- **A stale server.** The backend had no auto-reload, so a fixed bug kept showing up in test results for hours. Restart after backend edits.

## Capture quality: what the numbers said

- **Mean brightness cannot detect "dark" on a phone.** Auto-exposure keeps the mean near 90 even when nothing is bright. On 8 real frames the unreadable plates had a 95th-percentile brightness of 155-156 and the readable ones 193-219, so the gate uses p95 >= 170 plus blur (Laplacian variance) >= 120. Provisional: 8 frames is too few, and the real eval set replaces it.
- **Kotlin and Python gates disagreed, and it let a bad frame through.** On the same real frames the app read blur 3-14x higher than the server (11047 vs 2499; a smeared plate 503 vs 35), because one big bilinear downscale aliases and inflates the Laplacian variance. The smeared plate passed the app's gate. Fixed by halving repeatedly (a 2x2 average, like PIL) and re-measured on the emulator: 33 vs 35 on the smeared frame, 2171 vs 2499 on a sharp one. Lesson: an "identical math" port is not identical until you compare numbers on real frames.
- **Retake design.** One spoken instruction at a time, at most 2 prompts, then save the best of a 3-frame burst flagged low-quality. Blocking the tech in an attic is worse than a flagged bad photo. Verified on the emulator (two prompts, then a low-quality save).

## What I would ask Meta, or test next

1. Does the production Speech/mic path exist for third-party apps, and what is its latency? If not, voice-by-phone is the only option.
2. Is there any supported way to learn that the glasses left Bluetooth range other than session state? A real event would replace the polling watchdog.
3. With real glasses: does `capturePhoto()` return a different resolution than the stream, and how long does a burst of three take? I assumed about 250 ms apart.
4. Measure real ASR error on commands in a noisy room. One misheard word ("naeplate") was seen already; the parser tolerates 1-2 edits but the real rate is unknown.
