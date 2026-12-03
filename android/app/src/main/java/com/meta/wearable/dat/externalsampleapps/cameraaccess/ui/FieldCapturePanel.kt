package com.meta.wearable.dat.externalsampleapps.cameraaccess.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.meta.wearable.dat.externalsampleapps.cameraaccess.BuildConfig
import com.meta.wearable.dat.externalsampleapps.cameraaccess.fieldcapture.FieldCaptureViewModel
import kotlinx.coroutines.launch

/** Glove-sized controls (>=64dp), one big status line, no menus. Everything else happens by voice. */
@Composable
fun FieldCapturePanel(vm: FieldCaptureViewModel, requestMic: suspend () -> Boolean, modifier: Modifier = Modifier) {
  val s by vm.ui.collectAsStateWithLifecycle()
  val scope = rememberCoroutineScope()
  var typed by remember { mutableStateOf("") }
  val fieldColors = OutlinedTextFieldDefaults.colors(focusedTextColor = Color.White, unfocusedTextColor = Color.White, focusedLabelColor = Color(0xFF90CAF9), unfocusedLabelColor = Color(0xFFB0BEC5))
  val btnColors = ButtonDefaults.outlinedButtonColors(contentColor = Color.White)
  val warn = s.reconnecting || s.pending > 0

  Surface(modifier = modifier.fillMaxWidth().statusBarsPadding(), color = Color(0xF5101418), shape = androidx.compose.foundation.shape.RoundedCornerShape(16.dp)) {
    Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
      Text(s.message, color = if (s.reconnecting) Color(0xFFFFB74D) else Color.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
      Text(
          (if (s.listening) "● mic on" else "○ mic off") + "   saved ${s.saved}   upload queue ${s.pending}" + if (warn && s.pending > 0) " (offline ok)" else "",
          color = Color(0xFFB0BEC5), fontSize = 14.sp)
      s.uploadError?.let { Text("upload: $it", color = Color(0xFFFFB74D), fontSize = 14.sp) }
      if (s.heard.isNotEmpty()) Text("heard: \"${s.heard}\"", color = Color(0xFF90CAF9), fontSize = 14.sp)
      Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        if (!s.walking) {
          Button(onClick = { scope.launch { requestMic(); vm.startWalk() } }, modifier = Modifier.weight(1f).height(64.dp)) { Text("START WALK", fontSize = 18.sp) }
        } else {
          OutlinedButton(onClick = { if (s.paused) vm.resumeWalk() else vm.pauseWalk() }, colors = btnColors, modifier = Modifier.weight(1f).height(64.dp)) {
            Text(if (s.paused) "RESUME" else "PAUSE", fontSize = 18.sp)
          }
          Button(onClick = vm::stopWalk, modifier = Modifier.weight(1f).height(64.dp)) { Text("END WALK", fontSize = 18.sp) }
        }
      }
      if (BuildConfig.DEBUG) { // typed commands: test without a mic, and for demos in noisy rooms
        OutlinedTextField(typed, { typed = it }, label = { Text("debug: type a command") }, singleLine = true, colors = fieldColors, modifier = Modifier.fillMaxWidth(),
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send), keyboardActions = KeyboardActions(onSend = { vm.onTranscript(typed); typed = "" })) // Enter sends: scripted walks do not depend on button position
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
          OutlinedButton(onClick = { vm.onTranscript(typed); typed = "" }, colors = btnColors) { Text("Send") }
          OutlinedButton(onClick = vm::flushNow, colors = btnColors) { Text("Upload now") }
        }
        OutlinedTextField(s.serverUrl, vm::setServerUrl, label = { Text("server (adb reverse: http://127.0.0.1:8000)") }, singleLine = true, colors = fieldColors, modifier = Modifier.fillMaxWidth())
      }
    }
  }
}
