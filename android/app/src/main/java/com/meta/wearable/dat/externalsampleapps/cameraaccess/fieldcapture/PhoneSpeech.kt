package com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import java.util.Locale

/**
 * Phone-mic continuous recognizer. Fallback because Mock Device Kit documents no mic path
 * (see README "Voice"). Restarts itself after every utterance/timeout; prefers offline recognition
 * because the tech may have no signal.
 */
class PhoneSpeech(private val ctx: Context, private val onFinal: (String) -> Unit, private val onState: (Boolean) -> Unit) {
  private val main = Handler(Looper.getMainLooper())
  private var rec: SpeechRecognizer? = null
  private var running = false

  private val intent =
      Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
        putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
        putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault())
      }

  private val listener =
      object : RecognitionListener {
        override fun onResults(results: Bundle?) {
          results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.let(onFinal)
          restart(100)
        }

        override fun onError(error: Int) =
            restart(if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) 1000 else 200)

        override fun onReadyForSpeech(params: Bundle?) = onState(true)
        override fun onBeginningOfSpeech() {}
        override fun onRmsChanged(rmsdB: Float) {}
        override fun onBufferReceived(buffer: ByteArray?) {}
        override fun onEndOfSpeech() {}
        override fun onPartialResults(partialResults: Bundle?) {}
        override fun onEvent(eventType: Int, params: Bundle?) {}
      }

  fun start() {
    main.post {
      if (running || !SpeechRecognizer.isRecognitionAvailable(ctx)) return@post
      running = true
      rec = SpeechRecognizer.createSpeechRecognizer(ctx).also { it.setRecognitionListener(listener) }
      rec?.startListening(intent)
    }
  }

  private fun restart(delayMs: Long) {
    main.postDelayed({ if (running) rec?.startListening(intent) }, delayMs)
  }

  fun stop() {
    main.post {
      running = false
      rec?.destroy()
      rec = null
      onState(false)
    }
  }
}

/** Spoken feedback: the tech is not looking at the phone. */
class Speaker(ctx: Context) {
  private var ready = false
  private val tts: TextToSpeech = TextToSpeech(ctx) { ready = it == TextToSpeech.SUCCESS }

  fun say(text: String) {
    if (ready) tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, text.hashCode().toString())
  }

  fun close() = tts.shutdown()
}
