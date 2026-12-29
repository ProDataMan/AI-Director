package io.github.prodataman.aidirector.core.protocol

import java.io.File
import java.io.RandomAccessFile
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.longOrNull

/** The v1 transfer operations, client side. Paths never cross the connection. */
object Wire {
    private fun readLong(channel: Duplex): Long =
        (Frames.readFrame(channel.input) as? JsonPrimitive)?.takeUnless { it.isString }?.longOrNull
            ?: throw ProtocolException("Expected a number")

    private fun expect(channel: Duplex, word: String) {
        val got = Frames.readFrame(channel.input)
        if (got !is JsonPrimitive || !got.isString || got.content != word) throw ProtocolException("Expected $word")
    }

    /** Sends every file in [folder] (sorted by name) and returns the bytes sent this session. Success means "saved". */
    fun upload(
        channel: Duplex,
        key: ByteArray,
        folder: File,
        progress: (sent: Long, total: Long) -> Unit = { _, _ -> },
        cancelled: () -> Boolean = { false },
    ): Long {
        val files = folder.listFiles()?.filter { it.isFile }?.sortedBy { it.name } ?: throw ProtocolException("No package")
        val items = files.map { Item(Digest.sha256Hex(it), it.name, it.length()).also(Item::check) }
        SessionAuth.authenticateClient(channel.input, channel.output, key)
        Frames.writeFrame(channel.output, Json.encodeToJsonElement(items))
        val total = items.sumOf { it.size }
        var covered = 0L
        var sent = 0L
        val buf = ByteArray(Frames.BLOCK)
        for ((file, item) in files.zip(items)) {
            val offset = readLong(channel)
            if (offset !in 0..item.size) throw ProtocolException("Invalid offset")
            covered += offset
            progress(covered, total)
            RandomAccessFile(file, "r").use { raf ->
                raf.seek(offset)
                var left = item.size - offset
                while (left > 0) {
                    if (cancelled()) throw CancelledException()
                    val n = raf.read(buf, 0, minOf(left, buf.size.toLong()).toInt())
                    if (n < 0) throw ProtocolException("File changed while sending")
                    channel.output.write(buf, 0, n)
                    left -= n; sent += n; covered += n
                    progress(covered, total)
                }
            }
            channel.output.flush()
        }
        expect(channel, "saved")
        return sent
    }
}

private inline fun <reified T> Json.Default.encodeToJsonElement(value: T): JsonElement =
    Json.encodeToJsonElement(kotlinx.serialization.serializer(), value)
