package com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture

import java.nio.file.Files
import kotlin.test.Test
import kotlin.test.assertContains
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

class FieldCaptureTest {
  @Test
  fun voice() {
    assertEquals(VoiceCommand.Nameplate, VoiceCommandParser.parse("Capture nameplate"))
    assertEquals(VoiceCommand.Nameplate, VoiceCommandParser.parse("capture name plate."))
    assertEquals(VoiceCommand.Damage("kitchen", "north wall"), VoiceCommandParser.parse("capture damage, kitchen, north wall"))
    assertEquals(VoiceCommand.Damage("master bedroom", "ceiling"), VoiceCommandParser.parse("Capture damage master bedroom ceiling"))
    assertEquals(VoiceCommand.Damage("hallway", null), VoiceCommandParser.parse("capture damage hallway"))
    assertEquals(VoiceCommand.Note("subfloor soft by the cabinet"), VoiceCommandParser.parse("Note: subfloor soft by the cabinet"))
    assertEquals(VoiceCommand.Nameplate, VoiceCommandParser.parse("capture naeplate")) // real ASR output on a phone
    assertEquals(VoiceCommand.Damage("kitchen", "wall"), VoiceCommandParser.parse("capture damaged kitchen wall"))
    assertNull(VoiceCommandParser.parse("capture the moment"))
    assertNull(VoiceCommandParser.parse("capture name"))
    assertNull(VoiceCommandParser.parse("note:"))
  }

  @Test
  fun quality() {
    val w = 100
    val h = 100
    val rnd = java.util.Random(1)
    assertTrue(QualityGate.assess(IntArray(w * h) { rnd.nextInt(256) }, w, h).ok)
    assertContains(QualityGate.assess(IntArray(w * h) { 128 }, w, h).reasons, "blurry")
    assertEquals("too_dark", QualityGate.assess(IntArray(w * h) { rnd.nextInt(20) }, w, h).reasons.first())
    // phone auto-exposure keeps the mean near 90, but nothing in the frame is actually bright
    val dim = java.util.Random(2)
    assertEquals("too_dark", QualityGate.assess(IntArray(w * h) { 80 + dim.nextInt(30) }, w, h).reasons.first())
  }

  @Test
  fun queueKeepsOrderAndSurvivesOffline() {
    val q = CaptureQueue(Files.createTempDirectory("q").toFile())
    q.enqueue("001", "{}", byteArrayOf(1))
    q.enqueue("002", "{}", null)
    q.enqueue("003", "{}", null)
    val got = mutableListOf<String>()
    assertEquals(1, q.flush { id, _, _ -> if (id == "002") false else { got += id; true } })
    assertEquals(listOf("002", "003"), q.pending())
    assertEquals(2, q.flush { id, _, _ -> got += id; true })
    assertEquals(listOf("001", "002", "003"), got)
    assertTrue(q.pending().isEmpty())
  }
}
