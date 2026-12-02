package com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture

sealed interface VoiceCommand {
  data object Nameplate : VoiceCommand

  data class Damage(val room: String?, val surface: String?) : VoiceCommand

  data class Note(val text: String) : VoiceCommand
}

object VoiceCommandParser {
  private val surfaces = setOf("wall", "ceiling", "floor", "cabinet", "cupboard", "window", "door", "subfloor")
  private val modifiers = setOf("north", "south", "east", "west", "left", "right", "back", "front", "upper", "lower")

  /** Returns null for anything that is not one of the three commands (ASR noise must not trigger a capture). */
  fun parse(raw: String): VoiceCommand? {
    val t = raw.lowercase().replace("name plate", "nameplate").replace(Regex("[^a-z0-9: ]"), " ").trim()
    val words = t.split(Regex("\\s+")).filter { it.isNotEmpty() }
    if (words.isEmpty()) return null
    if (words[0].startsWith("note")) {
      val text = raw.trim().replaceFirst(Regex("(?i)^note\\s*:?\\s*"), "")
      return if (text.isBlank()) null else VoiceCommand.Note(text)
    }
    if (!near(words[0], "capture") || words.size < 2) return null
    return when {
      near(words[1], "nameplate") -> VoiceCommand.Nameplate
      near(words[1], "damage") -> parseDamage(words.drop(2))
      else -> null
    }
  }

  /** Speech recognizers mangle words ("naeplate" was heard on a real phone): accept 1-2 edits on long words. */
  private fun near(heard: String, want: String): Boolean =
      heard == want || (heard.length >= 5 && editDistance(heard, want) <= if (want.length >= 8) 2 else 1)

  private fun editDistance(a: String, b: String): Int {
    var prev = IntArray(b.length + 1) { it }
    for (i in 1..a.length) {
      val cur = IntArray(b.length + 1).also { it[0] = i }
      for (j in 1..b.length) cur[j] = minOf(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + if (a[i - 1] == b[j - 1]) 0 else 1)
      prev = cur
    }
    return prev[b.length]
  }

  private fun parseDamage(w: List<String>): VoiceCommand {
    val si = w.indexOfLast { it in surfaces }
    if (si < 0) return VoiceCommand.Damage(room = w.joinToString(" ").ifEmpty { null }, surface = null)
    var start = si
    while (start > 0 && w[start - 1] in modifiers) start--
    return VoiceCommand.Damage(
        room = w.take(start).joinToString(" ").ifEmpty { null },
        surface = w.subList(start, si + 1).joinToString(" "))
  }
}
