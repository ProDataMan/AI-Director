package io.github.prodataman.aidirector.core.protocol

import java.io.File
import java.io.IOException
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class InteropTest {
    @get:Rule val tmp = TemporaryFolder()
    private val key = ByteArray(16) { (it * 7).toByte() }

    @Before fun psk() = PeerHarness.requirePsk()

    private fun project(large: Boolean = false): File {
        val folder = tmp.newFolder("project")
        PeerHarness.fixture(folder, large)
        File(folder, "shots.json").writeText(
            """[{"effect":"cut","file":"001.mp4","seconds":0.5,"start":0.1},{"effect":"cut","file":"002.jpg","seconds":1.0,"start":0.0}]""")
        File(folder, "directions.json").writeText("[]")
        return folder
    }

    @Test
    fun uploadsPackageToLinuxPeer() {
        val folder = project()
        val root = tmp.newFolder("root")
        val server = PeerHarness.serve(root, key, "upload")
        server.connect().use { socket -> PskChannel.open(socket, key).use { Wire.upload(it, key, folder, Wire.inventory(folder)) } }
        val saved = File(server.result()["saved"]!!.jsonPrimitive.content)
        for (name in listOf("001.mp4", "002.jpg")) {
            assertArrayEquals(name, File(folder, name).readBytes(), File(saved, name).readBytes())
        }
    }

    @Test
    fun wrongKeyFailsCleanly() {
        val folder = project()
        val server = PeerHarness.serve(tmp.newFolder("root"), key, "upload")
        val start = System.nanoTime()
        try {
            server.connect().use { socket ->
                PskChannel.open(socket, ByteArray(16) { 9 }).use { Wire.upload(it, ByteArray(16) { 9 }, folder, Wire.inventory(folder)) }
            }
            fail("upload with wrong key succeeded")
        } catch (e: IOException) {
            assertTrue("expected AuthException, got $e", e is AuthException)
            assertEquals("The key doesn't match this computer", e.message)
        }
        assertTrue(System.nanoTime() - start < 10_000_000_000)
        assertTrue(server.result().containsKey("error"))
    }

    @Test
    fun sortsItemsAndReportsProgress() {
        val folder = project()
        val server = PeerHarness.serve(tmp.newFolder("root"), key, "upload")
        var last = 0L to 0L
        val sent = server.connect().use { s -> PskChannel.open(s, key).use { Wire.upload(it, key, folder, Wire.inventory(folder), { a, b -> last = a to b }) } }
        val total = folder.listFiles()!!.sumOf { it.length() }
        assertEquals(total, sent)
        assertEquals(total to total, last)
        server.result()
    }

    @Test
    fun resumesAfterInterruptedUpload() {
        val folder = project(large = true)
        val size = File(folder, "001.mp4").length()
        assertTrue("fixture too small: $size", size > 300_000)
        val root = tmp.newFolder("root")
        val first = PeerHarness.serve(root, key, "upload")
        var covered = 0L
        try {
            first.connect().use { s ->
                PskChannel.open(s, key).use { Wire.upload(it, key, folder, Wire.inventory(folder), { c, _ -> covered = c }, { covered >= 100_000 }) }
            }
            fail("cancel did not stop the upload")
        } catch (_: CancelledException) {
        }
        assertTrue(first.result().containsKey("error"))
        val again = ByteArray(16) { 3 }
        val second = PeerHarness.serve(root, again, "upload")
        var resumedAt = -1L
        second.connect().use { s ->
            PskChannel.open(s, again).use { Wire.upload(it, again, folder, Wire.inventory(folder), { c, _ -> if (resumedAt < 0) resumedAt = c }) }
        }
        assertTrue("resumed at $resumedAt", resumedAt >= 100_000)
        val saved = File(second.result()["saved"]!!.jsonPrimitive.content)
        assertArrayEquals(File(folder, "001.mp4").readBytes(), File(saved, "001.mp4").readBytes())
    }

    @Test
    fun downloadsReturn() {
        val folder = project()
        val movie = File(folder, "001.mp4")
        val server = PeerHarness.serve(tmp.newFolder("root"), key, "return", listOf(movie.path))
        val inbox = tmp.newFolder("inbox")
        val got = server.connect().use { s -> PskChannel.open(s, key).use { Wire.download(it, key, inbox) } }
        assertEquals(Digest.sha256Hex(movie) + ".mp4", got.name)
        assertArrayEquals(movie.readBytes(), got.readBytes())
        assertTrue(server.result().containsKey("sent"))
    }

    @Test
    fun reviewsThreeLooks() {
        val folder = project(large = true)
        val small = tmp.newFolder("small").also { PeerHarness.fixture(it) }
        val movies = listOf("travel=${File(folder, "001.mp4")}", "adventure=${File(small, "001.mp4")}", "cinematic=${File(folder, "002.jpg")}")
        val server = PeerHarness.serve(tmp.newFolder("root"), key, "review", movies)
        val inbox = tmp.newFolder("inbox")
        val got = server.connect().use { s -> PskChannel.open(s, key).use { Wire.review(it, key, inbox, { _, _ -> }) } }
        assertEquals(listOf("travel", "adventure", "cinematic"), got.map { it.first })
        assertArrayEquals(File(small, "001.mp4").readBytes(), got[1].second.readBytes())
        assertEquals("cinematic", File(inbox, got[2].second.nameWithoutExtension + ".look").readText())
        assertTrue(server.result().containsKey("sent"))
    }
}
