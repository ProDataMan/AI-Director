package io.github.prodataman.aidirector.ui

import android.net.Uri
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import io.github.prodataman.aidirector.AppGraph
import io.github.prodataman.aidirector.media.MediaStoreShot
import io.github.prodataman.aidirector.net.UPLOAD_SERVICE
import io.github.prodataman.aidirector.net.WifiSockets
import io.github.prodataman.aidirector.session.SendSession
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SendScreen(graph: AppGraph, review: ReviewState, back: () -> Unit) {
    val context = LocalContext.current
    val pair = remember { PairState() }
    val scope = rememberCoroutineScope()
    var job by remember { mutableStateOf<Job?>(null) }
    val session = remember { SendSession(graph.stager, WifiSockets(context)) }
    Scaffold(topBar = { TopAppBar(title = { Text("Send to computer") }, navigationIcon = { TextButton(back, enabled = !pair.working) { Text("Back") } }) }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            PairPanel(pair, UPLOAD_SERVICE)
            if (pair.working) OutlinedButton({ job?.cancel() }, Modifier.fillMaxWidth()) { Text("Cancel transfer") }
            else Button({
                val endpoint = pair.endpoint!!; val key = pair.key!!
                pair.working = true; pair.status = "Preparing full originals…"; pair.progress = 0f
                job = scope.launch {
                    val draft = review.editor.draft
                    val sources = draft.marks.filter { it.keep }.map { MediaStoreShot.from(graph.resolver, Uri.parse(it.uri)) }
                    val result = session.send(draft, sources, endpoint, key) { sent, total ->
                        pair.progress = if (total > 0) sent.toFloat() / total else 0f
                        pair.status = "Sending ${sent / 1_048_576} of ${total / 1_048_576} MB"
                    }
                    pair.working = false
                    pair.status = result.fold({ "Saved on the computer. You can disconnect." }, { SendSession.message(it) + " · Try again with a fresh key if it expired." })
                    if (result.isSuccess) pair.key = null
                }
            }, Modifier.fillMaxWidth(), enabled = pair.endpoint != null && pair.key != null) { Text("Send approved project") }
        }
    }
}
