package io.github.prodataman.aidirector.core.pkg

import java.io.ByteArrayInputStream
import java.io.File
import java.io.FilterInputStream
import java.io.InputStream
import kotlin.random.Random
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class PackageStagerTest {
    @get:Rule val tmp = TemporaryFolder()

    private class Source(
        override val displayName: String,
        override val mimeType: String,
        override val isVideo: Boolean,
        val bytes: ByteArray = displayName.toByteArray(),
        val chunk: Int = Int.MAX_VALUE,
    ) : ShotSource {
        override fun open(): InputStream = object : FilterInputStream(ByteArrayInputStream(bytes)) {
            override fun read(b: ByteArray, off: Int, len: Int) = super.read(b, off, minOf(len, chunk))
        }
    }

    private var encoded = 0
    private val jpeg = JpegEncoder { input, out -> encoded++; out.write("JPEG:".toByteArray()); input.copyTo(out) }
    private fun stager() = PackageStager(tmp.root, jpeg)
    private val video = Source("a.MP4", "video/mp4", true)
    private val photo = Source("b.jpg", "image/jpeg", false)

    @Test
    fun namesFilesInTimelineOrder() {
        val folder = stager().stage(listOf(Shot(video, 0.25, 0.5), Shot(photo, 0.0, 2.0)))
        assertEquals(listOf("001.mp4", "002.jpg", "directions.json", "shots.json"), folder.list()!!.sorted())
        assertArrayEquals(video.bytes, File(folder, "001.mp4").readBytes())
        assertArrayEquals(photo.bytes, File(folder, "002.jpg").readBytes())
    }

    @Test
    fun writesExactShotsJson() {
        val folder = stager().stage(listOf(Shot(video, 0.25, 0.5), Shot(photo, 0.0, 2.0)))
        assertEquals(
            """[{"effect":"cut","file":"001.mp4","seconds":0.5,"start":0.25},{"effect":"cut","file":"002.jpg","seconds":2.0,"start":0.0}]""",
            File(folder, "shots.json").readText())
        assertEquals("[]", File(folder, "directions.json").readText())
    }

    @Test
    fun writesDirectionsWithSortedKeys() {
        val folder = stager().stage(listOf(Shot(video, 0.0, 1.0), Shot(photo, 0.0, 2.0)), listOf(Cue(1.0, 2.0, 1, "slow")))
        assertEquals("""[{"offset":1.0,"seconds":2.0,"shot":1,"suggestion":"slow"}]""", File(folder, "directions.json").readText())
    }

    @Test
    fun briefIsTrimmedAndOmittedWhenBlank() {
        val blank = stager().stage(listOf(Shot(video, 0.0, 1.0), Shot(photo, 0.0, 2.0)), brief = "  ")
        assertFalse(File(blank, "brief.json").exists())
        val set = stager().stage(listOf(Shot(video, 0.0, 1.0), Shot(photo, 0.0, 2.0)), brief = " sunset ")
        assertEquals("""{"text":"sunset"}""", File(set, "brief.json").readText())
    }

    @Test
    fun nonJpegPhotoIsEncoded() {
        val heic = Source("c.HEIC", "image/heic", false)
        val folder = stager().stage(listOf(Shot(video, 0.0, 1.0), Shot(heic, 0.0, 2.0)))
        assertEquals(1, encoded)
        assertTrue(File(folder, "002.jpg").readText().startsWith("JPEG:"))
    }

    @Test
    fun referenceIsCopiedWhole() {
        val ref = Source("ref.mov", "video/quicktime", true)
        val folder = stager().stage(listOf(Shot(video, 0.0, 1.0), Shot(photo, 0.0, 2.0)), reference = ref)
        assertArrayEquals(ref.bytes, File(folder, "reference.bin").readBytes())
    }

    @Test
    fun unsupportedVideoIsRefusedAndNothingRemains() {
        val e = assertThrows(UnsupportedShotException::class.java) {
            stager().stage(listOf(Shot(Source("clip.3gp", "video/3gpp", true), 0.0, 1.0), Shot(photo, 0.0, 2.0)))
        }
        assertEquals(0, e.index)
        assertEquals("clip.3gp", e.displayName)
        assertTrue(tmp.root.list()!!.none { it.startsWith("Reel-") })
    }

    @Test
    fun shotCountIsTwoToTwentyFive() {
        assertThrows(IllegalArgumentException::class.java) { stager().stage(listOf(Shot(video, 0.0, 1.0))) }
        assertThrows(IllegalArgumentException::class.java) { stager().stage(List(26) { Shot(photo, 0.0, 2.0) }) }
        assertEquals(27, stager().stage(List(25) { Shot(photo, 0.0, 2.0) }).list()!!.size)
    }

    @Test
    fun copiesByStreaming() {
        val big = Source("big.mov", "video/quicktime", true, Random(3).nextBytes(5 * 1024 * 1024), chunk = 8192)
        val folder = stager().stage(listOf(Shot(big, 0.0, 1.0), Shot(photo, 0.0, 2.0)))
        assertArrayEquals(big.bytes, File(folder, "001.mov").readBytes())
    }
}
