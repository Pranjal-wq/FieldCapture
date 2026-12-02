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
