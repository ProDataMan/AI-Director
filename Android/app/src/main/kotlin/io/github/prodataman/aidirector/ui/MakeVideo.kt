package io.github.prodataman.aidirector.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import io.github.prodataman.aidirector.AppGraph
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import java.io.File

/** One render at a time; cancelling always resets the screen. */
class MakeState {
    var working by mutableStateOf(false)
        private set
    var progress by mutableFloatStateOf(0f)
        private set
    var status by mutableStateOf("")
        private set
    var result by mutableStateOf<File?>(null)
        private set

    fun run(scope: CoroutineScope, block: suspend (progress: (Float) -> Unit) -> Result<File>): Job {
        working = true
        progress = 0f
        result = null
        status = "Making your video…"
        return scope.launch {
            try {
                block { progress = it }
                    .onSuccess { result = it; status = "Your video is ready" }
                    .onFailure { status = it.message ?: "Couldn't make the video" }
            } catch (e: CancellationException) {
                status = "Cancelled"
                throw e
            } finally {
                working = false
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MakeVideoScreen(graph: AppGraph, review: ReviewState, finished: () -> Unit, back: () -> Unit) {
    val state = remember { MakeState() }
    // Leaving the screen cancels this scope, which stops the render and deletes its work.
    val scope = rememberCoroutineScope()
    var job by remember { mutableStateOf<Job?>(null) }
    fun start() { job = state.run(scope) { graph.render.render(review.editor.draft, it) } }
    LaunchedEffect(Unit) { start() }
    BackHandler(state.working) { job?.cancel() }
    Scaffold(topBar = { TopAppBar(title = { Text("Make video") }) }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(state.status)
            if (state.working) {
                LinearProgressIndicator({ state.progress }, Modifier.fillMaxWidth())
                Text("${(state.progress * 100).toInt()} % · keep the app open")
                OutlinedButton({ job?.cancel() }, Modifier.fillMaxWidth()) { Text("Cancel") }
            } else {
                if (state.result != null) {
                    Button(finished, Modifier.fillMaxWidth()) { Text("Watch, save or share") }
                } else {
                    Button(::start, Modifier.fillMaxWidth()) { Text("Try again") }
                }
                OutlinedButton(back, Modifier.fillMaxWidth()) { Text("Back to project") }
            }
        }
    }
}
