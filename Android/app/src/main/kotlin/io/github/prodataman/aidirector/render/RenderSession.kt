package io.github.prodataman.aidirector.render

import android.content.Context
import android.net.Uri
import android.os.Handler
import android.os.Looper
import androidx.media3.transformer.Composition
import androidx.media3.transformer.ExportException
import androidx.media3.transformer.ExportResult
import androidx.media3.transformer.ProgressHolder
import androidx.media3.transformer.Transformer
import io.github.prodataman.aidirector.core.draft.Draft
import io.github.prodataman.aidirector.core.draft.Mark
import io.github.prodataman.aidirector.core.render.Probe
import io.github.prodataman.aidirector.core.render.Segment
import io.github.prodataman.aidirector.core.render.effectArgs
import io.github.prodataman.aidirector.core.render.plan
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.awaitCancellation
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.runInterruptible
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import java.io.File
import java.io.IOException
import java.util.UUID
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

/** FFmpeg encodes through the phone's hardware H.264 encoder (Task 1 gate). */
const val ENCODER = "h264_mediacodec"

/** Probe → FFmpeg effect clips → Media3 export → `finished/<uuid>.mp4`. The work folder is always deleted. */
class RenderSession(
    private val context: Context,
    private val finished: File,
    private val cache: File,
    private val ff: Ffmpeg = Ffmpeg(context),
) {
    suspend fun render(draft: Draft, progress: (Float) -> Unit): Result<File> {
        val id = UUID.randomUUID().toString()
        val work = File(cache, "render-$id").apply { mkdirs() }
        return try {
            Result.success(run(draft, id, work, progress))
        } catch (e: CancellationException) {
            Spawn.cancel()
            throw e
        } catch (e: Exception) {
            Result.failure(e)
        } finally {
            work.deleteRecursively()
        }
    }

    private suspend fun run(draft: Draft, id: String, work: File, progress: (Float) -> Unit): File {
        val kept = draft.marks.filter { it.keep }
        val segments = plan(kept)
        require(segments.isNotEmpty()) { "Turn on at least one shot" }

        // 1. Probe the videos (10 %): HDR anywhere turns on tone mapping.
        var hdr = false
        kept.forEachIndexed { i, m ->
            if (m.isVideo) {
                val info = try { probe(m) } catch (e: IOException) {
                    throw IOException("Shot ${i + 1} can't be read. Pick it again or turn it off.", e)
                }
                hdr = hdr || info.hdr
            }
            progress(0.1f * (i + 1) / kept.size)
        }

        // 2. Effect shots through FFmpeg (30 %).
        val effects = segments.filterIsInstance<Segment.Effect>()
        val items = segments.map { seg ->
            when (seg) {
                is Segment.Plain -> seg to kept[seg.index].uri
                is Segment.Effect -> {
                    val clip = clip(seg, kept[seg.index], work)
                    progress(0.1f + 0.3f * (effects.indexOf(seg) + 1) / effects.size)
                    Segment.Plain(seg.index, seg.frames, 0.0, true) to Uri.fromFile(clip).toString()
                }
            }
        }
        progress(0.4f)

        // 3. Export (60 %). If the phone can't decode a source, re-render plain videos with FFmpeg once.
        val out = File(work, "out.mp4")
        try {
            export(compose(items, draft.muted, draft.fades, hdr), out, progress)
        } catch (e: ExportException) {
            if (e.errorCode !in DECODER_ERRORS) throw IOException(e.message ?: "Couldn't make the video", e)
            val again = items.map { (seg, uri) ->
                val mark = kept[seg.index]
                if (!mark.isVideo || uri.startsWith("file:")) seg to uri
                else {
                    val clip = try { clip(Segment.Effect(seg.index, seg.frames, seg.start, true, "cut"), mark, work) }
                    catch (io: IOException) { throw IOException("Shot ${seg.index + 1} can't be rendered on this phone", io) }
                    Segment.Plain(seg.index, seg.frames, 0.0, true) to Uri.fromFile(clip).toString()
                }
            }
            out.delete()
            try {
                export(compose(again, draft.muted, draft.fades, hdr), out, progress)
            } catch (e2: ExportException) {
                throw IOException("A shot can't be rendered on this phone", e2)
            }
        }

        val dest = File(finished, "$id.mp4")
        finished.mkdirs()
        if (!out.renameTo(dest)) { out.copyTo(dest, overwrite = true); out.delete() }
        progress(1f)
        return dest
    }

    private suspend fun probe(m: Mark) = killable {
        context.contentResolver.openFileDescriptor(Uri.parse(m.uri), "r")?.use { Probe.parse(ff.ffprobeJson(it)) }
            ?: throw IOException("No file")
    }

    private suspend fun clip(seg: Segment.Effect, m: Mark, work: File): File = killable {
        val out = File(work, "%03d.mp4".format(seg.index + 1))
        val fd = context.contentResolver.openFileDescriptor(Uri.parse(m.uri), "r") ?: throw IOException("No file")
        fd.use { ff.ffmpeg(effectArgs(seg, ENCODER, out.path), listOf(it)) }
        out
    }

    /** Runs FFmpeg work so that cancelling the coroutine kills the child at once instead of waiting for it. */
    private suspend fun <T> killable(block: () -> T): T = coroutineScope {
        var done = false
        val watcher = launch { try { awaitCancellation() } finally { if (!done) Spawn.cancel() } }
        try {
            runInterruptible(Dispatchers.IO) { block() }
        } finally {
            done = true
            watcher.cancel()
        }
    }

    /** Runs a Transformer export on the main looper and maps its progress to 40–100 %. */
    private suspend fun export(composition: Composition, out: File, progress: (Float) -> Unit) = withContext(Dispatchers.Main) {
        suspendCancellableCoroutine { cont ->
            val handler = Handler(Looper.getMainLooper())
            val holder = ProgressHolder()
            lateinit var transformer: Transformer
            val poll = object : Runnable {
                override fun run() {
                    if (transformer.getProgress(holder) == Transformer.PROGRESS_STATE_AVAILABLE) {
                        progress(0.4f + 0.6f * holder.progress / 100f)
                    }
                    handler.postDelayed(this, 200)
                }
            }
            transformer = transformer(context, object : Transformer.Listener {
                override fun onCompleted(composition: Composition, exportResult: ExportResult) {
                    handler.removeCallbacks(poll)
                    cont.resume(Unit)
                }

                override fun onError(composition: Composition, exportResult: ExportResult, exportException: ExportException) {
                    handler.removeCallbacks(poll)
                    cont.resumeWithException(exportException)
                }
            })
            cont.invokeOnCancellation {
                handler.post { handler.removeCallbacks(poll); transformer.cancel() }
            }
            transformer.start(composition, out.path)
            handler.post(poll)
        }
    }

    private companion object {
        val DECODER_ERRORS = setOf(
            ExportException.ERROR_CODE_DECODER_INIT_FAILED,
            ExportException.ERROR_CODE_DECODING_FAILED,
            ExportException.ERROR_CODE_DECODING_FORMAT_UNSUPPORTED,
        )
    }
}
