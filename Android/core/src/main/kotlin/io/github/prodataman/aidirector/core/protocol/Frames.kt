package io.github.prodataman.aidirector.core.protocol

import java.io.EOFException
import java.io.InputStream
import java.io.OutputStream
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement

/** Length-prefixed JSON frames: 4-byte big-endian length then UTF-8 JSON, 1..65536 bytes. */
object Frames {
    const val MAX_FRAME = 65_536
    const val BLOCK = 1_048_576

    fun writeFrame(out: OutputStream, json: JsonElement) {
        val data = Json.encodeToString(JsonElement.serializer(), json).toByteArray(Charsets.UTF_8)
        if (data.isEmpty() || data.size > MAX_FRAME) throw ProtocolException("Frame too large")
        val n = data.size
        out.write(byteArrayOf((n ushr 24).toByte(), (n ushr 16).toByte(), (n ushr 8).toByte(), n.toByte()))
        out.write(data)
        out.flush()
    }

    fun readFrame(input: InputStream): JsonElement {
        val h = readFully(input, 4)
        val n = ((h[0].toInt() and 0xff) shl 24) or ((h[1].toInt() and 0xff) shl 16) or
            ((h[2].toInt() and 0xff) shl 8) or (h[3].toInt() and 0xff)
        if (n <= 0 || n > MAX_FRAME) throw ProtocolException("Invalid frame length")
        return Json.parseToJsonElement(readFully(input, n).toString(Charsets.UTF_8))
    }

    fun readFully(input: InputStream, n: Int): ByteArray {
        val buf = ByteArray(n)
        var read = 0
        while (read < n) {
            val got = input.read(buf, read, n - read)
            if (got < 0) throw EOFException()
            read += got
        }
        return buf
    }
}
