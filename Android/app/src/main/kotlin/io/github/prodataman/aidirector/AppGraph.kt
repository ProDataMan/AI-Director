package io.github.prodataman.aidirector

import android.content.Context
import io.github.prodataman.aidirector.core.draft.DraftStore
import io.github.prodataman.aidirector.core.pkg.PackageStager
import io.github.prodataman.aidirector.media.BitmapJpeg
import java.io.File

/** App-wide objects. Drafts and finished videos live in app-private storage. */
class AppGraph(context: Context) {
    val resolver = context.contentResolver
    val drafts = DraftStore(File(context.filesDir, "drafts"))
    val stagingDir = File(context.cacheDir, "staging").apply { mkdirs() }
    val stager = PackageStager(stagingDir, BitmapJpeg)
    val finishedDir = File(context.filesDir, "Finished").apply { mkdirs() }
}
