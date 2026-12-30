package io.github.prodataman.aidirector.core.protocol

import java.io.InputStream
import java.io.OutputStream
import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/** Session proof after TLS, matching linux_peer.authenticate and Nearby.swift (RFC 5869, one block). */
object SessionAuth {
    private val INFO = "ReelDirector-v1-session".toByteArray(Charsets.UTF_8)

    private fun hmac(key: ByteArray, data: ByteArray): ByteArray =
        Mac.getInstance("HmacSHA256").run { init(SecretKeySpec(key, "HmacSHA256")); doFinal(data) }

    fun sessionKey(key: ByteArray): ByteArray = hmac(hmac(ByteArray(32), key), INFO + byteArrayOf(1))

    fun proof(session: ByteArray, role: Int, transcript: ByteArray): ByteArray =
        hmac(session, byteArrayOf(role.toByte()) + transcript)

    fun random32(): ByteArray = ByteArray(32).also { SecureRandom().nextBytes(it) }

    /** Client side: send nonce, read peer nonce, send proof (role 0), verify the server's proof (role 1). */
    fun authenticateClient(input: InputStream, out: OutputStream, key: ByteArray, nonce: ByteArray = random32()) {
        val session = sessionKey(key)
        out.write(nonce); out.flush()
        val peer = Frames.readFully(input, 32)
        val transcript = nonce + peer
        out.write(proof(session, 0, transcript)); out.flush()
        if (!MessageDigest.isEqual(Frames.readFully(input, 32), proof(session, 1, transcript))) throw AuthException()
    }
}
