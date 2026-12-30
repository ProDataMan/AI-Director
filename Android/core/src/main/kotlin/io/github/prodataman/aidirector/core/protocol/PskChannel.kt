package io.github.prodataman.aidirector.core.protocol

import java.io.Closeable
import java.io.InputStream
import java.io.OutputStream
import java.net.Socket
import java.security.SecureRandom
import org.bouncycastle.tls.AlertDescription
import org.bouncycastle.tls.BasicTlsPSKIdentity
import org.bouncycastle.tls.CipherSuite
import org.bouncycastle.tls.ProtocolVersion
import org.bouncycastle.tls.PSKTlsClient
import org.bouncycastle.tls.TlsClientProtocol
import org.bouncycastle.tls.TlsFatalAlert
import org.bouncycastle.tls.TlsFatalAlertReceived
import org.bouncycastle.tls.crypto.impl.bc.BcTlsCrypto

/** A TLS stream over one socket; closing it closes TLS and the socket. */
class Duplex(val input: InputStream, val output: OutputStream, private val onClose: () -> Unit) : Closeable {
    override fun close() = onClose()
}

/**
 * TLS 1.2 PSK client matching Nearby.swift: identity ReelDirector-v1, only TLS_PSK_WITH_AES_128_GCM_SHA256.
 * Bouncy Castle is used because the platform TLS does not offer this cipher.
 */
object PskChannel {
    const val IDENTITY = "ReelDirector-v1"

    fun open(socket: Socket, key: ByteArray): Duplex {
        val client = object : PSKTlsClient(BcTlsCrypto(SecureRandom()), BasicTlsPSKIdentity(IDENTITY, key.copyOf())) {
            override fun getSupportedVersions(): Array<ProtocolVersion> = ProtocolVersion.TLSv12.only()
            override fun getSupportedCipherSuites(): IntArray = intArrayOf(CipherSuite.TLS_PSK_WITH_AES_128_GCM_SHA256)
        }
        val protocol = TlsClientProtocol(socket.getInputStream(), socket.getOutputStream())
        try {
            protocol.connect(client)
        } catch (e: Exception) {
            socket.close()
            // A PSK mismatch surfaces as a record-MAC or decrypt alert from either side.
            val alert = (e as? TlsFatalAlertReceived)?.alertDescription ?: (e as? TlsFatalAlert)?.alertDescription
            if (alert == AlertDescription.bad_record_mac || alert == AlertDescription.decrypt_error) throw AuthException()
            throw if (e is java.io.IOException) e else java.io.IOException(e)
        }
        return Duplex(protocol.inputStream, protocol.outputStream) {
            runCatching { protocol.close() }
            socket.close()
        }
    }
}
