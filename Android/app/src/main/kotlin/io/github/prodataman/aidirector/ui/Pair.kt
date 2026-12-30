package io.github.prodataman.aidirector.ui

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.material3.Button
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import io.github.prodataman.aidirector.core.protocol.PairingCode
import io.github.prodataman.aidirector.net.Discovery
import io.github.prodataman.aidirector.net.Endpoint
import io.github.prodataman.aidirector.net.QrScanner
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import androidx.compose.runtime.LaunchedEffect
import androidx.activity.compose.BackHandler

/** Picks a computer (discovered or typed) and a key (QR or typed). The key stays in memory only. */
class PairState {
    var endpoint by mutableStateOf<Endpoint?>(null)
    /** Service name of the chosen computer; a fresh pairing re-advertises it on a new port. */
    var chosen by mutableStateOf<String?>(null)
    var key by mutableStateOf<ByteArray?>(null)
    var status by mutableStateOf("")
    var working by mutableStateOf(false)
    var progress by mutableStateOf(0f)

    fun choose(name: String?, e: Endpoint) { chosen = name; endpoint = e }

    fun update(found: List<Pair<String, Endpoint>>) {
        val name = chosen ?: return
        found.firstOrNull { it.first == name }?.let { endpoint = it.second }
    }

    /** Runs a transfer; the screen is always released, including on cancel. [block] returns the status text. */
    fun run(scope: CoroutineScope, block: suspend () -> String): Job {
        working = true
        progress = 0f
        return scope.launch {
            try {
                status = block()
            } catch (e: CancellationException) {
                status = "Transfer cancelled"
                throw e
            } finally {
                working = false
            }
        }
    }
}

@Composable
fun PairPanel(state: PairState, service: String) {
    val context = LocalContext.current
    val found by remember(service) { Discovery(context).browse(service) }.collectAsState(emptyList())
    var address by remember { mutableStateOf("") }
    var typed by remember { mutableStateOf("") }
    var scanning by remember { mutableStateOf(false) }
    val camera = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        if (ok) scanning = true else state.status = "Camera permission is needed to scan. You can type the key instead."
    }
    LaunchedEffect(found) { state.update(found) }
    BackHandler(state.working) { state.status = "Cancel the transfer before leaving this screen." }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Computer", style = MaterialTheme.typography.titleMedium)
        if (found.isEmpty()) Text("Searching the Wi-Fi network… Start receiving on the computer, or enter its address.",
            style = MaterialTheme.typography.bodySmall)
        found.forEach { (name, e) ->
            val chosen = state.endpoint == e
            (if (chosen) Button({ state.choose(name, e) }, Modifier.fillMaxWidth()) { Text("✓ $name · $e") }
             else OutlinedButton({ state.choose(name, e) }, Modifier.fillMaxWidth()) { Text("$name · $e") })
        }
        OutlinedTextField(address, { address = it; Endpoint.parse(it)?.let { e -> state.choose(null, e) } }, Modifier.fillMaxWidth(),
            label = { Text("Or enter address (192.168.1.20:port)") }, singleLine = true,
            isError = address.isNotBlank() && Endpoint.parse(address) == null)
        Text("Key", style = MaterialTheme.typography.titleMedium)
        if (state.key != null) {
            Row { Text("Key entered", Modifier.weight(1f)); TextButton({ state.key = null; typed = "" }) { Text("Forget key") } }
        } else if (scanning) {
            QrScanner(Modifier.fillMaxWidth().height(280.dp)) { code ->
                val key = PairingCode.parse(code)
                if (key != null) { state.key = key; scanning = false } else state.status = "That QR code isn't an AI Director key."
            }
            TextButton({ scanning = false }) { Text("Cancel scan") }
        } else {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button({
                    if (ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) scanning = true
                    else camera.launch(Manifest.permission.CAMERA)
                }) { Text("Scan QR code") }
            }
            OutlinedTextField(typed, { typed = it; PairingCode.parse(it)?.let { k -> state.key = k; typed = "" } }, Modifier.fillMaxWidth(),
                label = { Text("Or type the key shown on the computer") }, singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))
        }
        Text("Only use a key shown on your own computer. Keep both devices awake.", style = MaterialTheme.typography.bodySmall)
        if (state.working) LinearProgressIndicator({ state.progress }, Modifier.fillMaxWidth())
        if (state.status.isNotEmpty()) Text(state.status)
    }
    val view = LocalView.current
    DisposableEffect(state.working) { view.keepScreenOn = state.working; onDispose { view.keepScreenOn = false } }
}
