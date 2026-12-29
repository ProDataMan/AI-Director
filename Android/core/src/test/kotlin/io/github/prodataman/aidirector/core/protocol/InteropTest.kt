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
        server.connect().use { socket -> PskChannel.open(socket, key).use { Wire.upload(it, key, folder) } }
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
                PskChannel.open(socket, ByteArray(16) { 9 }).use { Wire.upload(it, ByteArray(16) { 9 }, folder) }
            }
            fail("upload with wrong key succeeded")
        } catch (_: IOException) {
        }
        assertTrue(System.nanoTime() - start < 10_000_000_000)
        assertTrue(server.result().containsKey("error"))
    }

    @Test
    fun sortsItemsAndReportsProgress() {
        val folder = project()
        val server = PeerHarness.serve(tmp.newFolder("root"), key, "upload")
        var last = 0L to 0L
        val sent = server.connect().use { s -> PskChannel.open(s, key).use { Wire.upload(it, key, folder, { a, b -> last = a to b }) } }
        val total = folder.listFiles()!!.sumOf { it.length() }
        assertEquals(total, sent)
        assertEquals(total to total, last)
        server.result()
    }
}
