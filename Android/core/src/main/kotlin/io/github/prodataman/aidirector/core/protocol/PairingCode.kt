package io.github.prodataman.aidirector.core.protocol

import java.util.Base64

/** Parses the receiver's QR payload `ReelDirector-v1:<base64>` or a typed base64 key. */
object PairingCode {
    const val PREFIX = "ReelDirector-v1:"

    fun parse(text: String): ByteArray? {
        val code = text.trim().removePrefix(PREFIX)
        return try {
            Base64.getDecoder().decode(code).takeIf { it.size == 16 }
        } catch (_: IllegalArgumentException) {
            null
        }
    }
}
