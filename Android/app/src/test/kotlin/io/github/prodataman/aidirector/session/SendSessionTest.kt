package io.github.prodataman.aidirector.session

import io.github.prodataman.aidirector.core.draft.Draft
import io.github.prodataman.aidirector.core.draft.Mark
import io.github.prodataman.aidirector.core.pkg.JpegEncoder
import io.github.prodataman.aidirector.core.pkg.PackageStager
import io.github.prodataman.aidirector.core.pkg.ShotSource
import io.github.prodataman.aidirector.net.Connector
import io.github.prodataman.aidirector.net.Endpoint
import java.io.ByteArrayInputStream
import java.net.ServerSocket
import java.net.Socket
import kotlin.concurrent.thread
import kotlinx.coroutines.runBlocking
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

    @Test
    fun cleansUpOnFailure() = runBlocking {
        val server = ServerSocket(0)
        thread { server.accept().close() } // hang up during the TLS handshake
        val connector = Connector { e -> Socket(e.host, e.port) }
        val draft = Draft("d", "T", listOf(Mark.create("u1", true, 5.0), Mark.create("u2", false, 0.0)), modified = 1)
        val result = SendSession(PackageStager(tmp.root, JpegEncoder { i, o -> i.copyTo(o) }), connector)
            .send(draft, listOf(Src("a.mp4", true), Src("b.jpg", false)), Endpoint("127.0.0.1", server.localPort), ByteArray(16)) { _, _ -> }
        server.close()
        assertTrue(result.isFailure)
        assertEquals(emptyList<String>(), tmp.root.list()!!.toList())
    }

    @Test
    fun keyMismatchHasPlainMessage() {
        assertEquals("The key doesn't match this computer",
            SendSession.message(io.github.prodataman.aidirector.core.protocol.AuthException()))
        assertEquals("Connect to Wi-Fi first", SendSession.message(java.io.IOException("Connect to Wi-Fi first")))
    }
}
