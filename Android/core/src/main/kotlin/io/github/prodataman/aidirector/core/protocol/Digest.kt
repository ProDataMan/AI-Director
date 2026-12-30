package io.github.prodataman.aidirector.core.protocol

import java.io.File
import java.security.MessageDigest

object Digest {
    /** Lowercase hex SHA-256, streamed in 1 MiB blocks so multi-GB originals never sit in memory. */
    fun sha256Hex(file: File): String {
        val md = MessageDigest.getInstance("SHA-256")
        val buf = ByteArray(Frames.BLOCK)
        file.inputStream().use { input ->
            while (true) {
                val n = input.read(buf)
                if (n < 0) break
                md.update(buf, 0, n)
            }
        }
        return md.digest().joinToString("") { "%02x".format(it) }
    }
}
