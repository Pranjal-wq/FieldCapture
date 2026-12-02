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
    if (words[0] != "capture" || words.size < 2) return null
    return when (words[1]) {
      "nameplate" -> VoiceCommand.Nameplate
      "damage" -> parseDamage(words.drop(2))
      else -> null
    }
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
