package io.github.prodataman.aidirector.ui

import android.net.Uri
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.RangeSlider
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.media3.common.MediaItem
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.ui.PlayerView
import io.github.prodataman.aidirector.core.draft.PHOTO_MAX
import io.github.prodataman.aidirector.core.draft.PHOTO_MIN
import io.github.prodataman.aidirector.core.render.EFFECTS
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Names shown for the on-phone effects. */
val EFFECT_NAMES = mapOf("cut" to "Cut", "pixel" to "Pixelate", "tiles" to "Tiles", "slow" to "Slow", "fast" to "Fast")

/** In point and out point (start + seconds) for a video; display length for a photo. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TrimScreen(state: ReviewState, index: Int, done: () -> Unit) {
    val mark = state.editor.draft.marks[index]
    var range by remember { mutableStateOf(mark.start.toFloat()..(mark.start + mark.seconds).toFloat()) }
    var photoSeconds by remember { mutableStateOf(mark.seconds.toFloat()) }
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val player = remember(mark.uri) {
        ExoPlayer.Builder(context).build().apply { setMediaItem(MediaItem.fromUri(Uri.parse(mark.uri))); prepare() }
    }
    DisposableEffect(player) { onDispose { player.release() } }
    LaunchedEffect(range.start) { if (mark.isVideo) player.seekTo((range.start * 1000).toLong()) }
    fun save() {
        if (mark.isVideo) state.edit { trim(index, range.start.toDouble(), (range.endInclusive - range.start).toDouble()) }
        else state.edit { trim(index, 0.0, photoSeconds.toDouble()) }
        done()
    }
    Scaffold(topBar = { TopAppBar(title = { Text("Shot ${index + 1}") }, actions = { TextButton(::save) { Text("Done") } }) }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            AndroidView({ PlayerView(it).apply { this.player = player; useController = false } },
                Modifier.fillMaxWidth().aspectRatio(9f / 16f, matchHeightConstraintsFirst = true).weight(1f))
            if (mark.isVideo) {
                val max = mark.duration.toFloat().coerceAtLeast(0.2f)
                RangeSlider(range, { r -> range = r.start..maxOf(r.endInclusive, r.start + 0.1f).coerceAtMost(max) }, valueRange = 0f..max)
                Text("In ${"%.2f".format(range.start)} s · out ${"%.2f".format(range.endInclusive)} s · ${"%.2f".format(range.endInclusive - range.start)} s")
                Button({
                    scope.launch {
                        player.seekTo((range.start * 1000).toLong()); player.play()
                        // playWhenReady stays true while buffering, unlike isPlaying.
                        while (player.playWhenReady && player.currentPosition < range.endInclusive * 1000) delay(30)
                        player.pause()
                    }
                }) { Text("Play selection") }
            } else {
                Slider(photoSeconds, { photoSeconds = it }, valueRange = PHOTO_MIN.toFloat()..PHOTO_MAX.toFloat())
                Text("Shown for ${"%.1f".format(photoSeconds)} s")
            }
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                for (e in EFFECTS) {
                    FilterChip(state.editor.draft.marks[index].effect == e, { state.edit { setEffect(index, e) } }, { Text(EFFECT_NAMES.getValue(e)) })
                }
            }
            Text("Phone video only. The computer always gets your full originals.", style = MaterialTheme.typography.bodySmall)
        }
    }
}
