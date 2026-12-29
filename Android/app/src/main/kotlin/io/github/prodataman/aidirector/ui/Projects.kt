package io.github.prodataman.aidirector.ui

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import io.github.prodataman.aidirector.AppGraph
import io.github.prodataman.aidirector.core.draft.Draft
import io.github.prodataman.aidirector.media.collectMarks
import io.github.prodataman.aidirector.media.markFor
import java.text.DateFormat
import java.util.Date
import java.util.UUID
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ProjectsScreen(graph: AppGraph, open: (String) -> Unit, receive: () -> Unit, finished: () -> Unit, about: () -> Unit) {
    var drafts by remember { mutableStateOf(emptyList<Draft>()) }
    var message by remember { mutableStateOf<String?>(null) }
    var renaming by remember { mutableStateOf<Draft?>(null) }
    val scope = rememberCoroutineScope()
    fun reload() {
        drafts = graph.drafts.list()
        message = graph.drafts.unreadable.takeIf { it > 0 }?.let { "$it project(s) could not be read" }
    }
    LaunchedEffect(Unit) { reload() }
    val pick = rememberLauncherForActivityResult(ActivityResultContracts.PickMultipleVisualMedia(25)) { uris: List<Uri> ->
        if (uris.isEmpty()) return@rememberLauncherForActivityResult
        scope.launch {
            val (marks, failed) = withContext(Dispatchers.IO) { collectMarks(uris) { markFor(graph.resolver, it) } }
            message = if (failed > 0) "$failed item(s) couldn't be read and were left out" else null
            if (marks.isEmpty()) return@launch
            val draft = Draft(UUID.randomUUID().toString(), "Reel " + DateFormat.getDateInstance().format(Date()), marks,
                modified = System.currentTimeMillis())
            graph.drafts.save(draft)
            open(draft.id)
        }
    }
    Scaffold(topBar = { TopAppBar(title = { Text("AI Director") }) }) { pad ->
        Column(Modifier.padding(pad).fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Button({ pick.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageAndVideo)) },
                Modifier.fillMaxWidth()) { Text("New project") }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(receive) { Text("Receive from computer") }
                TextButton(finished) { Text("Finished videos") }
                TextButton(about) { Text("About") }
            }
            message?.let { Text(it) }
            LazyColumn {
                items(drafts, key = { it.id }) { d ->
                    Row(Modifier.fillMaxWidth().clickable { open(d.id) }.padding(vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        d.marks.firstOrNull()?.let { Thumb(it.uri) }
                        Column(Modifier.weight(1f)) {
                            Text(d.name)
                            Text("${d.marks.count { it.keep }} shots · " + DateFormat.getDateTimeInstance().format(Date(d.modified)))
                        }
                        TextButton({ renaming = d }) { Text("Rename") }
                        TextButton({ graph.drafts.delete(d.id); reload() }) { Text("Delete") }
                    }
                    HorizontalDivider()
                }
            }
        }
    }
    renaming?.let { d ->
        var name by remember(d.id) { mutableStateOf(d.name) }
        AlertDialog(onDismissRequest = { renaming = null },
            confirmButton = { TextButton({ graph.drafts.save(d.copy(name = name.trim().ifEmpty { d.name }, modified = System.currentTimeMillis())); renaming = null; reload() }) { Text("Save") } },
            dismissButton = { TextButton({ renaming = null }) { Text("Cancel") } },
            title = { Text("Rename project") },
            text = { OutlinedTextField(name, { name = it }, singleLine = true) })
    }
}
