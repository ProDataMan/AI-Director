package io.github.prodataman.aidirector.core.protocol

import java.io.File
import java.io.PipedInputStream
import java.io.PipedOutputStream
import java.security.MessageDigest
import kotlin.concurrent.thread
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

/** Scripted server over pipes for return edge cases (no Python needed). */
class ReturnTest {
    @get:Rule val tmp = TemporaryFolder()
    private val key = ByteArray(16) { 5 }
    private val payload = ByteArray(300_000) { (it % 251).toByte() }
    private val digest = MessageDigest.getInstance("SHA-256").digest(payload).hex()

    private class Peer(val toClient: PipedOutputStream, val fromClient: PipedInputStream)

    private fun run(server: Peer.() -> Unit, client: (Duplex) -> Unit): List<JsonElement> {
        val c2s = PipedInputStream(2 shl 20); val s2cOut = PipedOutputStream()
        val s2c = PipedInputStream(s2cOut, 2 shl 20); val c2sOut = PipedOutputStream(c2s)
        val seen = mutableListOf<JsonElement>()
        var failure: Throwable? = null
        val t = thread {
            try {
                val peer = Peer(s2cOut, c2s)
                val nonce = SessionAuth.random32()
                s2cOut.write(nonce)
                val clientNonce = Frames.readFully(c2s, 32)
                val transcript = clientNonce + nonce
                val session = SessionAuth.sessionKey(key)
                Frames.readFully(c2s, 32)
                s2cOut.write(SessionAuth.proof(session, 1, transcript))
                seen += Frames.readFrame(c2s)
                peer.server()
            } catch (e: Throwable) { failure = e } finally { runCatching { s2cOut.close() } }
        }
        client(Duplex(s2c, c2sOut) {})
        t.join(10_000)
        failure?.let { throw it }
        return seen
    }

    private fun Peer.sendMovie() = Frames.writeFrame(toClient, Json.encodeToJsonElement(Movie.serializer(), Movie(digest, payload.size.toLong())))

    @Test
    fun verifiedFileIsAnsweredWithFullSize() {
        val inbox = tmp.newFolder()
        File(inbox, "$digest.mp4").writeBytes(payload)
        var offset: JsonElement? = null; var ack: JsonElement? = null
        val seen = run({ sendMovie(); offset = Frames.readFrame(fromClient); ack = Frames.readFrame(fromClient) }) {
            Wire.download(it, key, inbox)
        }
        assertEquals(JsonPrimitive("return-v1"), seen[0])
        assertEquals(JsonPrimitive(payload.size), offset)
        assertEquals(JsonPrimitive("verified"), ack)
    }

    @Test
    fun oversizePartialRestartsFromZero() {
        val inbox = tmp.newFolder()
        File(inbox, "$digest.partial").writeBytes(ByteArray(payload.size + 5))
        var offset: JsonElement? = null; var ack: JsonElement? = null
        var got: File? = null
        run({ sendMovie(); offset = Frames.readFrame(fromClient); toClient.write(payload); toClient.flush(); ack = Frames.readFrame(fromClient) }) {
            got = Wire.download(it, key, inbox)
        }
        assertEquals(JsonPrimitive(0), offset)
        assertEquals(JsonPrimitive("verified"), ack)
        assertArrayEquals(payload, got!!.readBytes())
    }

    @Test
    fun corruptedPayloadIsDeleted() {
        val inbox = tmp.newFolder()
        val bad = payload.copyOf().also { it[10] = (it[10] + 1).toByte() }
        assertThrows(ProtocolException::class.java) {
            run({ sendMovie(); Frames.readFrame(fromClient); toClient.write(bad); toClient.flush() }) {
                Wire.download(it, key, inbox)
            }
        }
        assertFalse(File(inbox, "$digest.partial").exists())
        assertFalse(File(inbox, "$digest.mp4").exists())
    }

    @Test
    fun cancelledDownloadStopsAndKeepsPartial() {
        val inbox = tmp.newFolder()
        assertThrows(CancelledException::class.java) {
            run({ sendMovie(); Frames.readFrame(fromClient); toClient.write(payload, 0, 100_000); toClient.flush(); Thread.sleep(500) }) {
                var got = 0L
                Wire.download(it, key, inbox, { n, _ -> got = n }) { got >= 50_000 }
            }
        }
        assertTrue(File(inbox, "$digest.partial").length() in 50_000..100_000)
    }
}
