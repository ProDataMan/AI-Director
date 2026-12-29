package io.github.prodataman.aidirector.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import io.github.prodataman.aidirector.render.Ffmpeg
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** App version, and the bundled FFmpeg's version, licence and source (LGPL obligations). */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AboutScreen(back: () -> Unit) {
    val context = LocalContext.current
    val app = remember { context.packageManager.getPackageInfo(context.packageName, 0).versionName }
    val licence = remember { context.assets.open("LICENSE-FFmpeg.md").bufferedReader().readText() }
    var ffmpeg by remember { mutableStateOf("") }
    LaunchedEffect(Unit) {
        ffmpeg = withContext(Dispatchers.IO) {
            runCatching { Ffmpeg(context).version().lineSequence().first() }.getOrElse { "FFmpeg unavailable: ${it.message}" }
        }
    }
    Scaffold(topBar = { TopAppBar(title = { Text("About") }, navigationIcon = { TextButton(back) { Text("Back") } }) }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("AI Director $app", style = MaterialTheme.typography.titleMedium)
            Text(ffmpeg)
            Text(licence, style = MaterialTheme.typography.bodySmall)
        }
    }
}
