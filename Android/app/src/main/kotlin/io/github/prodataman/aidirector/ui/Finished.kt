package io.github.prodataman.aidirector.ui

import android.content.Intent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.rememberCoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.FileProvider
import androidx.media3.common.MediaItem
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.ui.PlayerView
import io.github.prodataman.aidirector.AppGraph
import io.github.prodataman.aidirector.store.FinishedStore
import java.io.File
import java.text.DateFormat
import java.util.Date

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FinishedScreen(graph: AppGraph, back: () -> Unit) {
    val context = LocalContext.current
    val store = remember { FinishedStore(graph.finishedDir) }
    var files by remember { mutableStateOf(store.list()) }
    var playing by remember { mutableStateOf<File?>(null) }
    var status by remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()
    Scaffold(topBar = { TopAppBar(title = { Text("Finished videos") }, navigationIcon = { TextButton(back) { Text("Back") } },
        actions = { TextButton({ store.discardPartials(); status = "Partial downloads discarded" }) { Text("Discard partials") } }) }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            playing?.let { f ->
                val player = remember(f) { ExoPlayer.Builder(context).build().apply { setMediaItem(MediaItem.fromUri(f.toURI().toString())); prepare(); play() } }
                DisposableEffect(player) { onDispose { player.release() } }
                AndroidView({ PlayerView(it).apply { this.player = player } }, Modifier.fillMaxWidth().aspectRatio(9f / 16f, true).weight(1f))
                TextButton({ playing = null }) { Text("Close player") }
            }
            if (status.isNotEmpty()) Text(status)
            if (files.isEmpty()) Text("No finished videos yet. Use Receive from computer.")
            LazyColumn(Modifier.weight(1f)) {
                items(files, key = { it.name }) { f ->
                    Text((store.look(f)?.replaceFirstChar { it.uppercase() } ?: "Finished") + " · " +
                        DateFormat.getDateTimeInstance().format(Date(f.lastModified())) + " · ${f.length() / 1_048_576} MB")
                    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        TextButton({ playing = f }) { Text("Play") }
                        TextButton({
                            val uri = FileProvider.getUriForFile(context, context.packageName + ".files", f)
                            context.startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("video/mp4")
                                .putExtra(Intent.EXTRA_STREAM, uri).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION), "Share video"))
                        }) { Text("Share") }
                        TextButton({
                            status = "Saving…"
                            scope.launch {
                                status = withContext(Dispatchers.IO) {
                                    runCatching { store.saveToGallery(context, f); "Saved to Movies/AI Director" }.getOrElse { it.message ?: "Save failed" }
                                }
                            }
                        }) { Text("Save to gallery") }
                        TextButton({ if (playing == f) playing = null; store.delete(f); files = store.list() }) { Text("Delete") }
                    }
                    HorizontalDivider()
                }
            }
        }
    }
}
