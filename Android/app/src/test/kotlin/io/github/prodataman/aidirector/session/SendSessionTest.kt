package io.github.prodataman.aidirector.session

import io.github.prodataman.aidirector.core.draft.Draft
import io.github.prodataman.aidirector.core.draft.Mark
import io.github.prodataman.aidirector.core.pkg.JpegEncoder
import io.github.prodataman.aidirector.core.pkg.PackageStager
import io.github.prodataman.aidirector.core.pkg.ShotSource
import io.github.prodataman.aidirector.core.protocol.Wire
import io.github.prodataman.aidirector.net.Connector
import io.github.prodataman.aidirector.net.Endpoint
import java.io.ByteArrayInputStream
import java.io.IOException
import java.net.ServerSocket
import java.net.Socket
import kotlin.concurrent.thread
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class SendSessionTest {
    @get:Rule val tmp = TemporaryFolder()

    private class Src(override val displayName: String, override val isVideo: Boolean) : ShotSource {
        override val mimeType = if (isVideo) "video/mp4" else "image/jpeg"
        override fun open() = ByteArrayInputStream(displayName.toByteArray())
    }

    private val draft = Draft("d", "T", listOf(Mark.create("u1", true, 5.0), Mark.create("u2", false, 0.0)), modified = 1)
    private val sources = mapOf("u1" to Src("a.mp4", true), "u2" to Src("b.jpg", false))
    private fun stager() = PackageStager(tmp.root, JpegEncoder { i, o -> i.copyTo(o) })

    @Test
    fun cleansUpOnFailure() = runBlocking {
        val server = ServerSocket(0)
        thread { server.accept().close() } // hang up during the TLS handshake
        val connector = Connector { e -> Socket(e.host, e.port) }
        val result = SendSession(stager(), connector)
            .send(draft, { sources.getValue(it.uri) }, Endpoint("127.0.0.1", server.localPort), ByteArray(16)) { _, _ -> }
        server.close()
        assertTrue(result.isFailure)
        assertEquals(emptyList<String>(), tmp.root.list()!!.toList())
    }

    @Test
    fun hashesBeforeConnecting() = runBlocking {
        val events = mutableListOf<String>()
        val session = SendSession(stager(), { events += "connect"; throw IOException("stop") },
            inventory = { f -> events += "inventory"; Wire.inventory(f) })
        session.send(draft, { sources.getValue(it.uri) }, Endpoint("10.0.0.1", 1), ByteArray(16)) { _, _ -> }
        assertEquals(listOf("inventory", "connect"), events)
    }

    @Test
    fun unreadableShotFailsWithMessage() = runBlocking {
        val result = SendSession(stager(), { throw IOException("unreached") })
            .send(draft, { if (it.uri == "u2") throw SecurityException("revoked") else sources.getValue(it.uri) },
                Endpoint("10.0.0.1", 1), ByteArray(16)) { _, _ -> }
        assertEquals("Shot 2 is no longer available. Pick it again or turn it off.", result.exceptionOrNull()?.message)
        assertEquals(emptyList<String>(), tmp.root.list()!!.toList())
    }

    @Test
    fun cancelUnblocksStalledSend() = runBlocking {
        val server = ServerSocket(0)
        val held = mutableListOf<Socket>()
        thread { runCatching { held += server.accept() } } // accept, then never answer
        val job = launch(Dispatchers.IO) {
            SendSession(stager(), { e -> Socket(e.host, e.port) })
                .send(draft, { sources.getValue(it.uri) }, Endpoint("127.0.0.1", server.localPort), ByteArray(16)) { _, _ -> }
        }
        delay(500)
        withTimeout(3_000) { job.cancelAndJoin() }
        held.forEach { it.close() }; server.close()
    }

    @Test
    fun keyMismatchHasPlainMessage() {
        assertEquals("The key doesn't match this computer",
            SendSession.message(io.github.prodataman.aidirector.core.protocol.AuthException()))
        assertEquals("Connect to Wi-Fi first", SendSession.message(IOException("Connect to Wi-Fi first")))
    }
}
