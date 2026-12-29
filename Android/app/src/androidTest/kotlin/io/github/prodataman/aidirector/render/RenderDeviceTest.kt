package io.github.prodataman.aidirector.render

import android.content.ContentValues
import android.net.Uri
import android.os.ParcelFileDescriptor
import android.provider.MediaStore
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import io.github.prodataman.aidirector.core.draft.Draft
import io.github.prodataman.aidirector.core.draft.Mark
import kotlinx.coroutines.async
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.util.concurrent.CompletableFuture
import kotlin.math.abs

/** Renders generated sources on the phone and checks the result with the bundled ffprobe. */
@RunWith(AndroidJUnit4::class)
class RenderDeviceTest {
    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val ff = Ffmpeg(context)
    private val work = File(context.cacheDir, "render-test")
    private val finished = File(context.cacheDir, "render-test-finished")
    private val inserted = mutableListOf<Uri>()

    @Before fun setUp() { work.deleteRecursively(); finished.deleteRecursively(); work.mkdirs(); finished.mkdirs() }

    @After fun tearDown() {
        inserted.forEach { runCatching { context.contentResolver.delete(it, null, null) } }
        work.deleteRecursively(); finished.deleteRecursively()
        context.cacheDir.listFiles { f -> f.name.startsWith("render-") && f.isDirectory }.orEmpty()
            .forEach { it.deleteRecursively() }
    }

    private fun session() = RenderSession(context, finished, context.cacheDir)

    /** Makes a clip or photo with the bundled ffmpeg and adds it to MediaStore like a camera file. */
    private fun source(name: String, vararg args: String, photo: Boolean = false): String {
        val f = File(work, name)
        ff.ffmpeg(args.toList() + listOf("-y", f.path))
        val collection = if (photo) MediaStore.Images.Media.EXTERNAL_CONTENT_URI else MediaStore.Video.Media.EXTERNAL_CONTENT_URI
        val values = ContentValues().apply {
            put(MediaStore.MediaColumns.DISPLAY_NAME, "aidirector-test-$name")
            put(MediaStore.MediaColumns.MIME_TYPE, if (photo) "image/jpeg" else "video/mp4")
            put(MediaStore.MediaColumns.IS_PENDING, 1)
        }
        val uri = context.contentResolver.insert(collection, values)!!
        inserted += uri
        context.contentResolver.openOutputStream(uri)!!.use { out -> f.inputStream().use { it.copyTo(out) } }
        context.contentResolver.update(uri, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
        return uri.toString()
    }

    private fun video(name: String, seconds: Int = 1, size: String = "1080x1920", rate: Int = 30, extra: List<String> = emptyList(), audio: Boolean = true) =
        source(name, *(extra + listOf("-f", "lavfi", "-i", "testsrc2=s=$size:r=$rate:d=$seconds") +
            (if (audio) listOf("-f", "lavfi", "-i", "sine=d=$seconds", "-c:a", "aac", "-shortest") else emptyList()) +
            listOf("-c:v", "h264_mediacodec", "-b:v", "8M")).toTypedArray())

    private fun photo(name: String) =
        source(name, "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=1:d=1", "-frames:v", "1", photo = true)

    private fun mark(uri: String, isVideo: Boolean, seconds: Double, effect: String = "cut", duration: Double = 1.0) =
        Mark(uri, isVideo, if (isVideo) duration else 0.0, true, 0.0, seconds, effect)

    private fun draft(marks: List<Mark>, muted: Boolean = false, fades: Boolean = false) =
        Draft("t", "Test", marks, modified = 0, muted = muted, fades = fades)

    private fun render(d: Draft): File = runBlocking { withTimeout(600_000) { session().render(d) {}.getOrThrow() } }

    private fun probe(f: File): List<JsonObject> {
        val json = ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY).use { ff.ffprobeJson(it) }
        return Json.parseToJsonElement(json).jsonObject["streams"]!!.jsonArray.map { it.jsonObject }
    }

    private fun List<JsonObject>.of(type: String) = filter { it["codec_type"]!!.jsonPrimitive.content == type }
    private fun JsonObject.text(key: String) = this[key]?.jsonPrimitive?.content

    /** Mean RGB of the top-left 16×16 of the first frame of [f], after [filter]. */
    private fun corner(f: File, filter: String = "null"): List<Double> {
        val raw = File(work, "corner-${System.nanoTime()}.rgb")
        ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY).use { fd ->
            ff.ffmpeg(listOf("-i", "fd:3", "-vf", "$filter,crop=16:16:0:0", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-y", raw.path), listOf(fd))
        }
        val bytes = raw.readBytes().also { raw.delete() }
        return (0..2).map { c -> bytes.indices.filter { it % 3 == c }.map { bytes[it].toInt() and 0xff }.average() }
    }

    @Test fun basicMixedProject() {
        val clip = video("clip.mp4")
        val still = photo("still.jpg")
        val marks = (0 until 25).map { if (it % 2 == 0) mark(clip, true, 1.0) else mark(still, false, 1.0) }
        val out = render(draft(marks))
        val streams = probe(out)
        val v = streams.of("video").single()
        assertEquals("1080", v.text("width")); assertEquals("1920", v.text("height"))
        assertEquals("30/1", v.text("avg_frame_rate"))
        assertEquals("h264", v.text("codec_name"))
        assertTrue(v.text("nb_frames"), abs(v.text("nb_frames")!!.toInt() - 25 * 30) <= 25)
        assertEquals("aac", streams.of("audio").single().text("codec_name"))
    }

    @Test fun rotatedAndLandscapeFillUpright() {
        val src = File(work, "rotsrc.mp4")
        ff.ffmpeg(listOf("-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=1", "-c:v", "h264_mediacodec", "-b:v", "8M", "-y", src.path))
        // Rotated portrait: a landscape frame flagged to display upright as 1080 × 1920.
        val rotated = source("rot.mp4", "-display_rotation", "90", "-i", src.path, "-c", "copy")
        val landscape = video("land.mp4", size = "1920x1080", audio = false)
        for (uri in listOf(rotated, landscape)) {
            val out = render(draft(listOf(mark(uri, true, 1.0))))
            val v = probe(out).of("video").single()
            assertEquals("1080", v.text("width")); assertEquals("1920", v.text("height"))
            val sourceFile = File(work, if (uri == rotated) "rot.mp4" else "land.mp4")
            val want = corner(sourceFile, "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920")
            val got = corner(out)
            for (c in 0..2) assertTrue("$want vs $got", abs(want[c] - got[c]) <= 25.5)
        }
    }

    @Test fun sixtyFpsBecomesThirty() {
        val out = render(draft(listOf(mark(video("sixty.mp4", seconds = 3, rate = 60), true, 2.0, duration = 3.0))))
        val v = probe(out).of("video").single()
        assertEquals("30/1", v.text("avg_frame_rate"))
        assertTrue(v.text("nb_frames"), abs(v.text("nb_frames")!!.toInt() - 60) <= 1)
    }

    @Test fun audioSpansWholeVideo() {
        val marks = listOf(mark(video("loud.mp4"), true, 1.0), mark(video("quiet.mp4", audio = false), true, 1.0), mark(photo("p.jpg"), false, 1.0))
        val streams = probe(render(draft(marks)))
        val vDur = streams.of("video").single().text("duration")!!.toDouble()
        val aDur = streams.of("audio").single().text("duration")!!.toDouble()
        assertEquals(vDur, aDur, 0.1)
        assertTrue(probe(render(draft(marks, muted = true))).of("audio").isEmpty())
    }

    @Test fun hdrSourceIsToneMapped() {
        val hdr = runCatching {
            source("hlg.mp4", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=1,format=p010le",
                "-c:v", "hevc_mediacodec", "-profile:v", "main10", "-color_trc", "arib-std-b67",
                "-color_primaries", "bt2020", "-colorspace", "bt2020nc", "-b:v", "8M")
        }.getOrNull()
        assumeTrue("This phone's encoder can't make 10-bit HLG through FFmpeg", hdr != null)
        val trc = probe(render(draft(listOf(mark(hdr!!, true, 1.0))))).of("video").single().text("color_transfer")
        assertFalse(trc, trc == "arib-std-b67" || trc == "smpte2084")
    }

    @Test fun effectShotUsesFfmpeg() {
        val marks = listOf(mark(video("a.mp4"), true, 1.0, effect = "pixel"), mark(photo("b.jpg"), false, 1.0, effect = "tiles"))
        val v = probe(render(draft(marks))).of("video").single()
        assertTrue(v.text("nb_frames"), abs(v.text("nb_frames")!!.toInt() - 60) <= 2)
    }

    @Test fun fallsBackToFfmpeg() {
        // MPEG-4 Part 2 at 1080 × 1920 is outside what many phone decoders accept; if this one copes,
        // the normal path runs and the test still checks the frame count.
        val odd = source("odd.mp4", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=1", "-c:v", "mpeg4", "-q:v", "3")
        val v = probe(render(draft(listOf(mark(odd, true, 1.0))))).of("video").single()
        assertTrue(v.text("nb_frames"), abs(v.text("nb_frames")!!.toInt() - 30) <= 1)
    }

    @Test fun cancelLeavesNothing() = runBlocking {
        val clip = video("c.mp4", seconds = 2)
        val marks = (0 until 25).map { mark(clip, true, 2.0, effect = if (it % 5 == 0) "slow" else "cut", duration = 2.0) }
        val reached = CompletableFuture<Unit>()
        val job = async { session().render(draft(marks)) { if (it >= 0.2f) reached.complete(Unit) } }
        withTimeout(300_000) { while (!reached.isDone) kotlinx.coroutines.delay(50) }
        job.cancel()
        runCatching { job.await() }
        kotlinx.coroutines.delay(500)
        assertTrue(finished.listFiles().orEmpty().isEmpty())
        assertNull(context.cacheDir.listFiles { f -> f.name.startsWith("render-") && f.name != "render-test" && f.name != "render-test-finished" }?.firstOrNull())
    }
}
