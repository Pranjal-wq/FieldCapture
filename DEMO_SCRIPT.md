# Demo script (target 4:30, limit 5:00)

Setup before recording: emulator or phone running, backend up, `adb reverse` set, Mock Device Kit paired with video + still set, `jobs/` clean. Screen-record with `adb shell screenrecord` (or the phone's recorder) and add voice-over after.

| Time | Show | Say |
|---|---|---|
| 0:00 | Title, one sentence of the problem | A tech in an attic can't type; the back office needs a clean record. |
| 0:20 | App: Start session, START WALK; mock glasses streaming | Meta DAT session and stream; voice from the phone mic. |
| 0:50 | `capture nameplate` on a good plate -> "Nameplate saved" -> job JSON fields with confidence | Per-field confidence; make/model read, serial flagged for review. |
| 1:40 | **Failure:** nameplate on the dark photo -> spoken "Too dark. Turn on a light or step closer." | The on-device gate caught it before upload. |
| 2:10 | **Recovery:** better frame -> saved (retakes=1 in the record) | One instruction at a time, never blocks the tech after 2 prompts. |
| 2:40 | `capture damage kitchen floor`, then `note: subfloor soft by the dishwasher` | Size is a low-confidence guess; the note becomes an unquantified item for review. |
| 3:20 | Kill backend -> capture -> queue 1 -> restart backend -> drains | Offline queue, nothing lost. |
| 3:50 | PAUSE / RESUME / END WALK | Session lifecycle through the DAT. |
| 4:10 | Open `samples/job-*.json`: line items priced by code, `needs_review` flags | The LLM extracts, code prices. |
| 4:30 | Honest limits slide: reconnect not tested on real glasses, 40-photo eval, serial 14-43% (noisy) | What I'd do next. |

Do not film people or unpermitted property; use only your own photos/objects.
