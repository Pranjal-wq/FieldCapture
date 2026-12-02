package com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture

data class QualityThresholds(
    // From the 8 real walk frames (2026-12-02): readable plates scored blur 164-675 and p95 luma 193-219.
    // The two unreadable ones (motion blur, lens blocked / too far) scored blur 47 and 83, p95 luma 155-156.
    // Mean luma never fell under 80, because the phone auto-exposes, so a mean cutoff cannot see "dark".
    val blur: Double = 120.0,
    val lumaMin: Double = 45.0,
    val lumaMax: Double = 235.0,
    val highlightMin: Double = 170.0, // 95th-percentile luma; a scene with no bright surface is underexposed
    val framing: Double = 0.12,
)

data class QualityResult(val blur: Double, val luma: Double, val highlight: Double, val framing: Double, val reasons: List<String>) {
  val ok get() = reasons.isEmpty()

  /** One short prompt; a tech in gloves gets ONE instruction, not a list. */
  fun prompt(): String? =
      when (reasons.firstOrNull()) {
        "too_dark" -> "Too dark. Turn on a light or step closer."
        "too_bright" -> "Glare. Tilt slightly."
        "blurry" -> "Blurry. Hold still."
        "bad_framing" -> "Centre it in view."
        else -> null
      }
}

/** Mirror of backend/quality.py. Input: grayscale 0..255, already downscaled to <=320px longest side. */
object QualityGate {
  fun assess(g: IntArray, w: Int, h: Int, t: QualityThresholds = QualityThresholds()): QualityResult {
    require(w > 2 && h > 2 && g.size == w * h)
    var sum = 0.0
    for (v in g) sum += v
    val luma = sum / g.size

    var n = 0
    var s = 0.0
    var s2 = 0.0
    for (y in 1 until h - 1) for (x in 1 until w - 1) {
      val l = -4.0 * g[y * w + x] + g[(y - 1) * w + x] + g[(y + 1) * w + x] + g[y * w + x - 1] + g[y * w + x + 1]
      s += l
      s2 += l * l
      n++
    }
    val blur = s2 / n - (s / n) * (s / n)

    var total = 0.0
    var centre = 0.0
    for (y in 0 until h - 1) for (x in 0 until w - 1) {
      val e = (Math.abs(g[(y + 1) * w + x] - g[y * w + x]) + Math.abs(g[y * w + x + 1] - g[y * w + x])).toDouble()
      total += e
      if (y >= (h - 1) * 0.2 && y < (h - 1) * 0.8 && x >= (w - 1) * 0.2 && x < (w - 1) * 0.8) centre += e
    }
    val framing = centre / (total + 1e-6)

    val sorted = g.sorted()
    val highlight = sorted[(g.size * 95 / 100).coerceAtMost(g.size - 1)].toDouble()

    val reasons = buildList {
      if (blur < t.blur) add("blurry")
      if (luma < t.lumaMin || highlight < t.highlightMin) add("too_dark")
      if (luma > t.lumaMax) add("too_bright")
      if (framing < t.framing) add("bad_framing")
    }
    // darkness first: a dark frame always looks blurry, and the fix is light, not stillness
    return QualityResult(blur, luma, highlight, framing, reasons.sortedBy { if (it == "too_dark") 0 else 1 })
  }
}
