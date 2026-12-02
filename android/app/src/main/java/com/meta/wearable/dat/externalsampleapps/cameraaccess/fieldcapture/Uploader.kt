package com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture

import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.util.UUID
import org.json.JSONObject

/** Multipart POST of one queued capture to backend /capture. Plain HttpURLConnection: no dependency for 20 lines. */
object Uploader {
  enum class Result { OK, RETRY, REJECTED }

  /** Last failure reason, shown in the panel: a silent retry hid the cleartext-HTTP block on the first phone run. */
  @Volatile var lastError: String? = null

  fun send(baseUrl: String, metaJson: String, jpeg: ByteArray?): Result {
    val meta = JSONObject(metaJson)
    val boundary = "fc" + UUID.randomUUID().toString().replace("-", "")
    val c = URL("$baseUrl/capture").openConnection() as HttpURLConnection
    try {
      c.connectTimeout = 4000
      c.readTimeout = 60000 // vision call can take a while; connect timeout is the offline detector
      c.doOutput = true
      c.setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")
      c.outputStream.buffered().use { out ->
        for (k in meta.keys()) {
          out.write("--$boundary\r\nContent-Disposition: form-data; name=\"$k\"\r\n\r\n${meta.get(k)}\r\n".toByteArray())
        }
        if (jpeg != null) {
          out.write("--$boundary\r\nContent-Disposition: form-data; name=\"image\"; filename=\"f.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".toByteArray())
          out.write(jpeg)
          out.write("\r\n".toByteArray())
        }
        out.write("--$boundary--\r\n".toByteArray())
      }
      val code = c.responseCode
      lastError = if (code == 200) null else "HTTP $code"
      return when {
        code == 200 -> Result.OK
        code in 400..499 && code != 408 && code != 429 -> Result.REJECTED
        else -> Result.RETRY
      }
    } catch (e: IOException) {
      lastError = e.message ?: e.javaClass.simpleName
      return Result.RETRY
    } finally {
      c.disconnect()
    }
  }
}
