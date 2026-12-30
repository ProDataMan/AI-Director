package io.github.prodataman.aidirector.core.protocol

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class SessionAuthTest {
    private val key = ByteArray(16) { it.toByte() }
    private val client = ByteArray(32) { 0x11 }
    private val server = ByteArray(32) { 0x22 }
    private val session = SessionAuth.sessionKey(key)
    private val transcript = client + server

    @Test
    fun sessionKeyMatchesPythonPeer() {
        assertEquals("75821863b0a043d189336d080afaefcfa4913c60a5c790765c9f32d1a88244e3", session.hex())
    }

    @Test
    fun proofsMatchPythonPeer() {
        assertEquals("aa4826f22facc6ffe996f0654494979c0b700dae08bc8ef0ac0550f8cabf5274", SessionAuth.proof(session, 0, transcript).hex())
        assertEquals("3c58fd33dec17177831edd988cb969c3a64d847960a42fb353fe924ca6e7b7ec", SessionAuth.proof(session, 1, transcript).hex())
    }

    @Test
    fun clientWritesNonceThenProof() {
        val incoming = ByteArrayInputStream(server + SessionAuth.proof(session, 1, transcript))
        val out = ByteArrayOutputStream()
        SessionAuth.authenticateClient(incoming, out, key, client)
        assertArrayEquals(client + SessionAuth.proof(session, 0, transcript), out.toByteArray())
    }

    @Test
    fun alteredServerProofIsRejected() {
        val bad = SessionAuth.proof(session, 1, transcript).also { it[0] = (it[0].toInt() xor 1).toByte() }
        assertThrows(AuthException::class.java) {
            SessionAuth.authenticateClient(ByteArrayInputStream(server + bad), ByteArrayOutputStream(), key, client)
        }
    }
}
