package com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture

import java.net.InetAddress
import java.net.ServerSocket
import java.net.SocketTimeoutException
import kotlin.concurrent.thread
import kotlin.test.Test
import kotlin.test.assertContains
import kotlin.test.assertEquals

class UploaderTest {
  private val meta = """{"job_id":"j1","capture_id":"c1","kind":"note","text":"hi"}"""
  private val crlf = "\r\n"

  /** Minimal HTTP server on a raw socket (com.sun.net.httpserver is not on Android's compile classpath). */
  private fun withServer(status: Int, body: (String) -> Unit = {}, block: (String) -> Unit) {
    val ss = ServerSocket(0, 1, InetAddress.getLoopbackAddress())
    val t = thread {
      ss.accept().use { c ->
        c.soTimeout = 400 // request body is chunked; "idle for 400 ms" = client finished sending
        val buf = java.io.ByteArrayOutputStream()
        try {
          val b = ByteArray(4096)
          while (true) {
            val n = c.getInputStream().read(b)
            if (n < 0) break
            buf.write(b, 0, n)
          }
        } catch (e: SocketTimeoutException) {}
        body(buf.toByteArray().decodeToString())
        c.getOutputStream().write(("HTTP/1.1 $status X" + crlf + "Content-Length: 0" + crlf + "Connection: close" + crlf + crlf).toByteArray())
      }
    }
    try {
      block("http://127.0.0.1:${ss.localPort}")
    } finally {
      t.join(3000)
      ss.close()
    }
  }

  @Test fun okIsOk() = withServer(200) { assertEquals(Uploader.Result.OK, Uploader.send(it, meta, null)) }

  // 4xx = the server will never accept this item: park it, do not block the queue.
  @Test fun badRequestIsRejected() = withServer(400) { assertEquals(Uploader.Result.REJECTED, Uploader.send(it, meta, null)) }

  // 5xx / 429 / 408 = transient (Gemini 503 "high demand"): keep it queued.
  @Test
  fun serverErrorsRetry() {
    for (code in listOf(500, 503, 429, 408)) {
      withServer(code) { assertEquals(Uploader.Result.RETRY, Uploader.send(it, meta, null), "code $code") }
    }
  }

  @Test
  fun serverDownIsRetry() {
    assertEquals(Uploader.Result.RETRY, Uploader.send("http://127.0.0.1:1", meta, null)) // nothing listens on port 1
  }

  @Test
  fun sendsFieldsAndImage() {
    var seen = ""
    withServer(200, { seen = it }) { Uploader.send(it, meta, byteArrayOf(1, 2, 3)) }
    assertContains(seen, "name=\"capture_id\"")
    assertContains(seen, "name=\"image\"")
  }
}
