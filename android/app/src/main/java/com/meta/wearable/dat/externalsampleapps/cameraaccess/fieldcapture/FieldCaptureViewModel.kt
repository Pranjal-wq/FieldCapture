package com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture

import android.app.Application
import android.content.Context
import android.graphics.Bitmap
import android.net.ConnectivityManager
import android.net.Network
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.meta.wearable.dat.core.session.DeviceSessionState
import com.meta.wearable.dat.externalsampleapps.cameraaccess.camera.CameraViewModel
import java.io.ByteArrayOutputStream
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONObject

data class FieldUiState(
    val walking: Boolean = false,
    val paused: Boolean = false,
    val listening: Boolean = false,
    val heard: String = "",
    val message: String = "Tap START WALK",
    val pending: Int = 0,
    val saved: Int = 0,
    val reconnecting: Boolean = false,
    val serverUrl: String = "http://127.0.0.1:8000",
    val uploadError: String? = null,
)

enum class Recovery { UP, RECONNECT, RESTREAM, WAIT }

/** What the watchdog does for one observed connection state. Pure so it is unit-tested without glasses. */
fun recoveryAction(streaming: Boolean, state: DeviceSessionState, sessionActive: Boolean, hasStream: Boolean, busy: Boolean) = when {
  streaming -> Recovery.UP
  state == DeviceSessionState.STOPPED || state == DeviceSessionState.IDLE -> Recovery.RECONNECT
  sessionActive && !hasStream && !busy -> Recovery.RESTREAM
  else -> Recovery.WAIT // STARTING/STOPPING/PAUSED or mid-operation: do nothing, look again next second
}

/** 1s, 2s, 4s, 8s, 15s cap. */
fun backoffMs(attempt: Int) = (1000L shl attempt.coerceIn(0, 4)).coerceAtMost(15_000L)

/**
 * The FieldCapture loop: voice -> frame -> quality gate -> (retake | queue) -> upload.
 * Glasses connection is owned by [CameraViewModel]; this class only watches it and heals it.
 */
class FieldCaptureViewModel(app: Application, private val camera: CameraViewModel) : AndroidViewModel(app) {
  companion object {
    private const val BURST = 3 // frames grabbed per command; the sharpest wins (moving camera)
    private const val BURST_GAP_MS = 250L
    private const val MAX_RETAKE_PROMPTS = 2 // after this the best frame is saved flagged low-quality
    private const val FLUSH_EVERY_MS = 10_000L
    private const val GRAY_SIDE = 320
    private const val UPLOAD_SIDE = 1280
  }

  private val _ui = MutableStateFlow(FieldUiState())
  val ui: StateFlow<FieldUiState> = _ui.asStateFlow()

  private val queue = CaptureQueue(File(app.filesDir, "queue"))
  private val speaker = Speaker(app)
  private val speech = PhoneSpeech(app, ::onTranscript) { on -> _ui.update { it.copy(listening = on) } }
  private val flushLock = Mutex()
  private val captureLock = Mutex() // one command at a time: "capture nameplate" said twice must not race
  private var jobId = ""
  private var seq = 0
  private val retakes = mutableMapOf<String, Int>()
  private var watchdog: Job? = null
  private var userEnding = false
  private var thresholds = QualityThresholds()

  init {
    _ui.update { it.copy(pending = queue.pending().size) } // survives app kill: queue is on disk
    val cm = app.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
    cm.registerDefaultNetworkCallback(
        object : ConnectivityManager.NetworkCallback() {
          override fun onAvailable(network: Network) { flushNow() }
        })
    viewModelScope.launch {
      while (isActive) { delay(FLUSH_EVERY_MS); flushNow() } // covers server-down-but-network-up
    }
  }

  fun setServerUrl(url: String) = _ui.update { it.copy(serverUrl = url.trim().trimEnd('/')) }

  // ---- walk lifecycle: start / pause / resume / stop ----

  fun startWalk() {
    if (_ui.value.walking) return
    jobId = "job-" + SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date())
    seq = 0; retakes.clear(); userEnding = false
    _ui.update { it.copy(walking = true, paused = false, saved = 0, message = "Connecting to glasses…") }
    camera.startSession()
    speech.start()
    watchdog = viewModelScope.launch { watchConnection() }
  }

  fun pauseWalk() {
    if (!_ui.value.walking || _ui.value.paused) return
    camera.pauseSession()
    _ui.update { it.copy(paused = true, message = "Paused. Voice still works for notes.") }
  }

  fun resumeWalk() {
    if (!_ui.value.paused) return
    camera.resumeSession()
    _ui.update { it.copy(paused = false, message = "Listening") }
  }

  fun stopWalk() {
    userEnding = true
    watchdog?.cancel()
    speech.stop()
    camera.endSession()
    _ui.update { it.copy(walking = false, paused = false, reconnecting = false, message = "Walk ended. ${queue.pending().size} waiting to upload") }
    flushNow()
  }

  /**
   * Disconnect recovery. The SDK has no "disconnected" event (docs: link state + session STOPPED), and a stopped
   * session cannot be restarted, so we create a new one with exponential backoff and re-open the stream.
   */
  private suspend fun watchConnection() {
    var attempt = 0
    var wasUp = false
    while (viewModelScope.isActive && !userEnding) {
      delay(1000)
      val s = camera.uiState.value
      if (_ui.value.paused) continue
      val up = s.isStreaming
      when (recoveryAction(up, s.sessionState, s.isSessionActive, s.hasStream, s.isBusy)) {
        Recovery.UP -> {
          if (!wasUp) { speaker.say("Glasses ready"); _ui.update { it.copy(reconnecting = false, message = "Listening") } }
          attempt = 0
        }
        Recovery.RECONNECT -> {
          if (wasUp) speaker.say("Glasses disconnected. Reconnecting.")
          _ui.update { it.copy(reconnecting = true, message = "Glasses lost. Reconnecting (try ${attempt + 1})…") }
          delay(backoffMs(attempt))
          attempt++
          if (!userEnding && !camera.uiState.value.hasSession) camera.startSession()
        }
        Recovery.RESTREAM -> camera.startStreaming()
        Recovery.WAIT -> {}
      }
      wasUp = up
    }
  }

  // ---- voice ----

  /** Entry for both real speech and the debug text box. */
  fun onTranscript(text: String) {
    _ui.update { it.copy(heard = text) }
    when (val cmd = VoiceCommandParser.parse(text) ?: return) {
      is VoiceCommand.Note -> viewModelScope.launch { saveNote(cmd.text) }
      is VoiceCommand.Nameplate -> viewModelScope.launch { capture("nameplate", null, null) }
      is VoiceCommand.Damage -> viewModelScope.launch { capture("damage", cmd.room, cmd.surface) }
    }
  }

  private suspend fun saveNote(text: String) {
    enqueue("note", null, null, text, null, 0)
    say("Note saved")
  }

  private suspend fun capture(kind: String, room: String?, surface: String?) = captureLock.withLock {
    if (!_ui.value.walking || _ui.value.paused) return
    val key = "$kind|$room|$surface"
    val best = grabBest() ?: run { say("No camera. Try again."); return }
    val (bmp, q) = best
    val tries = retakes[key] ?: 0
    val scores = "blur ${q.blur.toInt()}  bright ${q.highlight.toInt()}"
    if (!q.ok && tries < MAX_RETAKE_PROMPTS) {
      retakes[key] = tries + 1
      say(q.prompt() ?: "Retake", "$scores. ${q.prompt() ?: "Retake"}")
      return
    }
    retakes.remove(key)
    enqueue(kind, room, surface, null, jpeg(bmp), tries, q)
    val spoken = if (q.ok) "${kind.replaceFirstChar { it.uppercase() }} saved" else "Saved, low quality. Check it later."
    say(spoken, "$spoken. $scores")
  }

  /** Several quick frames; return the best by (passes gate, then sharpness). Covers a moving camera. */
  private suspend fun grabBest(): Pair<Bitmap, QualityResult>? = withContext(Dispatchers.Default) {
    var best: Pair<Bitmap, QualityResult>? = null
    repeat(BURST) { i ->
      val b = camera.grabFrame()
      if (b != null) {
        val q = assess(b)
        val cur = best
        if (cur == null || (q.ok && !cur.second.ok) || (q.ok == cur.second.ok && q.blur > cur.second.blur)) best = b to q
        if (q.ok) return@withContext best // good enough, stop early: latency matters
      }
      if (i < BURST - 1) delay(BURST_GAP_MS)
    }
    best
  }

  private fun assess(b: Bitmap): QualityResult {
    // Halve until within 2x of the target: bilinear at exactly 0.5 is a 2x2 average, like PIL's reduce. A single big step aliases,
    // inflates the Laplacian variance 3-14x and let a smeared frame (server blur 35) pass with blur 503 on the app.
    var cur = b
    while (maxOf(cur.width, cur.height) >= 2 * GRAY_SIDE) cur = Bitmap.createScaledBitmap(cur, cur.width / 2, cur.height / 2, true)
    val s = GRAY_SIDE.toFloat() / maxOf(cur.width, cur.height)
    val small = Bitmap.createScaledBitmap(cur, (cur.width * s).toInt().coerceAtLeast(3), (cur.height * s).toInt().coerceAtLeast(3), true)
    val px = IntArray(small.width * small.height).also { small.getPixels(it, 0, small.width, 0, 0, small.width, small.height) }
    val gray = IntArray(px.size) { val c = px[it]; ((299 * (c shr 16 and 255) + 587 * (c shr 8 and 255) + 114 * (c and 255)) / 1000) }
    return QualityGate.assess(gray, small.width, small.height, thresholds)
  }

  private fun jpeg(b: Bitmap): ByteArray {
    val s = minOf(1f, UPLOAD_SIDE.toFloat() / maxOf(b.width, b.height))
    val out = if (s < 1f) Bitmap.createScaledBitmap(b, (b.width * s).toInt(), (b.height * s).toInt(), true) else b
    return ByteArrayOutputStream().also { out.compress(Bitmap.CompressFormat.JPEG, 85, it) }.toByteArray()
  }

  // ---- queue + upload ----

  private suspend fun enqueue(kind: String, room: String?, surface: String?, text: String?, jpeg: ByteArray?, retakeCount: Int, q: QualityResult? = null) {
    val id = "$jobId-${"%04d".format(++seq)}"
    val meta = JSONObject()
        .put("job_id", jobId).put("capture_id", id).put("kind", kind)
        .put("captured_at", SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US).format(Date()))
        .put("room", room ?: "").put("surface", surface ?: "").put("text", text ?: "").put("retakes", retakeCount)
    withContext(Dispatchers.IO) { queue.enqueue(id, meta.toString(), jpeg) }
    _ui.update { it.copy(pending = queue.pending().size, saved = it.saved + 1) }
    flushNow()
  }

  fun flushNow() {
    viewModelScope.launch(Dispatchers.IO) {
      if (!flushLock.tryLock()) return@launch // a flush is already running
      try {
        val url = _ui.value.serverUrl
        queue.flush { id, meta, jpg ->
          when (Uploader.send(url, meta, jpg)) {
            Uploader.Result.OK -> true
            Uploader.Result.REJECTED -> { queue.quarantine(id); true } // parked in queue/dead, queue keeps moving
            Uploader.Result.RETRY -> false
          }
        }
      } finally {
        flushLock.unlock()
        _ui.update { it.copy(pending = queue.pending().size, uploadError = if (queue.pending().isEmpty()) null else Uploader.lastError) }
      }
    }
  }

  private fun say(spoken: String, onScreen: String = spoken) {
    speaker.say(spoken)
    _ui.update { it.copy(message = onScreen) }
  }

  override fun onCleared() { speech.stop(); speaker.close(); super.onCleared() }

  class Factory(private val app: Application, private val camera: CameraViewModel) : ViewModelProvider.Factory {
    @Suppress("UNCHECKED_CAST")
    override fun <T : ViewModel> create(modelClass: Class<T>): T = FieldCaptureViewModel(app, camera) as T
  }
}
