package com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture

import java.io.File

/**
 * Crash-safe on-disk queue: <id>.json (+ <id>.jpg). The json is written tmp->rename and appears last,
 * so a kill mid-write never leaves a half item.
 */
class CaptureQueue(private val dir: File) {
  init {
    dir.mkdirs()
  }

  fun enqueue(id: String, metaJson: String, jpeg: ByteArray?) {
    if (jpeg != null) File(dir, "$id.jpg").writeBytes(jpeg)
    val tmp = File(dir, "$id.tmp")
    tmp.writeText(metaJson)
    check(tmp.renameTo(File(dir, "$id.json"))) { "queue rename failed" }
  }

  fun pending(): List<String> =
      (dir.listFiles { f -> f.extension == "json" } ?: emptyArray()).map { it.nameWithoutExtension }.sorted()

  fun meta(id: String) = File(dir, "$id.json").readText()

  fun jpeg(id: String): ByteArray? = File(dir, "$id.jpg").takeIf { it.exists() }?.readBytes()

  fun remove(id: String) {
    File(dir, "$id.json").delete()
    File(dir, "$id.jpg").delete()
  }

  /** Server rejected this item for good (4xx). Park it so it cannot block the queue, but never delete evidence. */
  fun quarantine(id: String) {
    val dead = File(dir, "dead").apply { mkdirs() }
    File(dir, "$id.json").renameTo(File(dead, "$id.json"))
    File(dir, "$id.jpg").renameTo(File(dead, "$id.jpg"))
  }

  /** Oldest first; stops at first failure (offline) to keep order. Server is idempotent on capture_id. */
  fun flush(send: (id: String, meta: String, jpeg: ByteArray?) -> Boolean): Int {
    var sent = 0
    for (id in pending()) {
      val ok = try { send(id, meta(id), jpeg(id)) } catch (e: java.io.IOException) { false }
      if (!ok) break
      remove(id)
      sent++
    }
    return sent
  }
}
