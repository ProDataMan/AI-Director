package io.github.prodataman.aidirector.ui

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import io.github.prodataman.aidirector.AppGraph
import io.github.prodataman.aidirector.core.draft.DraftEditor
import io.github.prodataman.aidirector.media.MediaStoreShot
import io.github.prodataman.aidirector.media.canSend
import android.net.Uri

/** Holds the open draft's editor and saves after every change. */
class ReviewState(private val graph: AppGraph, id: String) {
    val editor = DraftEditor(graph.drafts.list().first { it.id == id })
    var version by mutableStateOf(0)
        private set
    val names: Map<String, String> = editor.draft.marks.associate { m ->
        m.uri to runCatching { MediaStoreShot.from(graph.resolver, Uri.parse(m.uri)).displayName }.getOrDefault("Unavailable")
    }

    fun edit(change: DraftEditor.() -> Unit) {
        editor.change()
        graph.drafts.save(editor.draft.copy(modified = System.currentTimeMillis()))
        version++
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ReviewScreen(state: ReviewState, trim: (Int) -> Unit, send: () -> Unit, make: () -> Unit, back: () -> Unit) {
    @Suppress("UNUSED_VARIABLE") val v = state.version
    val draft = state.editor.draft
    val blocked = draft.marks.filter { it.keep }.firstOrNull { !canSend(state.names[it.uri] ?: "", it.isVideo) }
    val kept = draft.marks.count { it.keep }
    Scaffold(topBar = {
        TopAppBar(title = { Text(draft.name) }, navigationIcon = { TextButton(back) { Text("Projects") } },
            actions = {
                TextButton({ state.edit { undo() } }) { Text("Undo") }
                TextButton({ state.edit { redo() } }) { Text("Redo") }
            })
    }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            var brief by remember { mutableStateOf(draft.brief ?: "") }
            OutlinedTextField(brief, { brief = it; state.edit { setBrief(it) } }, Modifier.fillMaxWidth(),
                label = { Text("Brief for the computer (optional)") })
            Text("$kept shots kept · ${"%.1f".format(draft.marks.filter { it.keep }.sumOf { it.seconds })} s · tap a shot to trim")
            Text("Sending shares the full original videos, including sound, metadata and footage outside your trims.",
                style = MaterialTheme.typography.bodySmall)
            blocked?.let { Text("Can't be sent: ${state.names[it.uri]} is not MP4, MOV or M4V", color = MaterialTheme.colorScheme.error) }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Mute original audio", Modifier.weight(1f)); Switch(draft.muted, { m -> state.edit { setMuted(m) } })
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Fade through black", Modifier.weight(1f)); Switch(draft.fades, { f -> state.edit { setFades(f) } })
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(make, Modifier.weight(1f), enabled = kept in 2..25) { Text("Make video") }
                Button(send, Modifier.weight(1f), enabled = blocked == null && kept in 2..25) { Text("Send to computer") }
            }
            LazyColumn(Modifier.weight(1f)) {
                itemsIndexed(draft.marks, key = { i, m -> "$i:${m.uri}" }) { i, m ->
                    Row(Modifier.fillMaxWidth().clickable { trim(i) }.padding(vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Thumb(m.uri)
                        Column(Modifier.weight(1f)) {
                            Text("${i + 1}. ${state.names[m.uri]}")
                            Text(if (m.isVideo) "${"%.2f".format(m.start)}–${"%.2f".format(m.start + m.seconds)} s of ${"%.1f".format(m.duration)} s"
                                 else "Photo · ${"%.1f".format(m.seconds)} s", style = MaterialTheme.typography.bodySmall)
                            if (m.effect != "cut") Text("Phone video: ${EFFECT_NAMES[m.effect]}", style = MaterialTheme.typography.bodySmall)
                        }
                        TextButton({ state.edit { move(i, i - 1) } }, enabled = i > 0) { Text("Up") }
                        TextButton({ state.edit { move(i, i + 1) } }, enabled = i < draft.marks.lastIndex) { Text("Down") }
                        Switch(m.keep, { k -> state.edit { setKeep(i, k) } })
                    }
                    HorizontalDivider()
                }
            }
        }
    }
}
