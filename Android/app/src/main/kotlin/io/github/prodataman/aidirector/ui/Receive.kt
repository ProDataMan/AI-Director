package io.github.prodataman.aidirector.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import io.github.prodataman.aidirector.AppGraph
import io.github.prodataman.aidirector.net.RETURN_SERVICE
import io.github.prodataman.aidirector.net.WifiSockets
import io.github.prodataman.aidirector.session.ReceiveSession
import io.github.prodataman.aidirector.session.SendSession
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ReceiveScreen(graph: AppGraph, finished: () -> Unit, back: () -> Unit) {
    val context = LocalContext.current
    val pair = remember { PairState() }
    var looks by remember { mutableStateOf(false) }
    var job by remember { mutableStateOf<Job?>(null) }
    var done by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    val session = remember { ReceiveSession(graph.finishedDir, WifiSockets(context)) }
    Scaffold(topBar = { TopAppBar(title = { Text("Receive from computer") }, navigationIcon = { TextButton(back, enabled = !pair.working) { Text("Back") } }) }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Receive three looks (automatic batch)", Modifier.weight(1f)); Switch(looks, { looks = it }, enabled = !pair.working)
            }
            PairPanel(pair, RETURN_SERVICE)
            if (pair.working) OutlinedButton({ job?.cancel() }, Modifier.fillMaxWidth()) { Text("Cancel transfer") }
            else Button({
                val endpoint = pair.endpoint!!; val key = pair.key!!
                pair.working = true; pair.status = "Receiving…"; pair.progress = 0f
                job = scope.launch {
                    val result = session.receive(endpoint, key, looks) { got, total ->
                        pair.progress = if (total > 0) got.toFloat() / total else 0f
                        pair.status = "Received ${got / 1_048_576} of ${total / 1_048_576} MB"
                    }
                    pair.working = false
                    done = result.isSuccess
                    pair.status = result.fold({ "Received ${it.size} video(s)." }, { SendSession.message(it) })
                    if (result.isSuccess) pair.key = null
                }
            }, Modifier.fillMaxWidth(), enabled = pair.endpoint != null && pair.key != null) { Text("Receive video") }
            if (done) Button(finished, Modifier.fillMaxWidth()) { Text("Open finished videos") }
        }
    }
}
