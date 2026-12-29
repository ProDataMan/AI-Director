package io.github.prodataman.aidirector.core.protocol

import java.io.File
import java.io.RandomAccessFile
import kotlinx.serialization.builtins.ListSerializer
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
    /**
     * Hashes the package. Call before connecting: the server allows only 15 s between the TLS
     * handshake and the session proof, and multi-GB originals take longer than that to hash.
     */
    fun inventory(folder: File): List<Item> =
        (folder.listFiles()?.filter { it.isFile }?.sortedBy { it.name } ?: throw ProtocolException("No package"))
            .map { Item(Digest.sha256Hex(it), it.name, it.length()).also(Item::check) }

    fun upload(
        channel: Duplex,
        key: ByteArray,
        folder: File,
        items: List<Item>,
        progress: (sent: Long, total: Long) -> Unit = { _, _ -> },
        cancelled: () -> Boolean = { false },
    ): Long {
        val files = items.map { File(folder, it.name) }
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

    /** Single return (return-v1): resumes from <digest>.partial, publishes <digest>.mp4 only after verification. */
    fun download(channel: Duplex, key: ByteArray, folder: File, progress: (Long, Long) -> Unit = { _, _ -> },
                 cancelled: () -> Boolean = { false }): File {
        SessionAuth.authenticateClient(channel.input, channel.output, key)
        Frames.writeFrame(channel.output, JsonPrimitive("return-v1"))
        val movie = Json.decodeFromJsonElement(Movie.serializer(), Frames.readFrame(channel.input)).also(Movie::check)
        return receiveMedia(channel, movie, folder, progress, cancelled)
    }

    /** Review batch (review-v1): 1–4 looks; writes <digest>.look beside each verified movie. */
    fun review(channel: Duplex, key: ByteArray, folder: File, progress: (Long, Long) -> Unit,
               cancelled: () -> Boolean = { false }): List<Pair<String, File>> {
        SessionAuth.authenticateClient(channel.input, channel.output, key)
        Frames.writeFrame(channel.output, JsonPrimitive("review-v1"))
        val variants = Json.decodeFromJsonElement(ListSerializer(Variant.serializer()), Frames.readFrame(channel.input))
        if (variants.size !in 1..4) throw ProtocolException("Invalid review")
        variants.forEach { if (it.look !in LOOKS) throw ProtocolException("Invalid look"); it.movie.check() }
        val total = variants.sumOf { it.movie.size }
        var done = 0L
        return variants.map { v ->
            val base = done
            val file = receiveMedia(channel, v.movie, folder, { n, _ -> progress(base + n, total) }, cancelled)
            File(folder, "${v.movie.digest}.look").writeText(v.look)
            done += v.movie.size
            progress(done, total)
            v.look to file
        }
    }

    private fun receiveMedia(channel: Duplex, movie: Movie, folder: File, progress: (Long, Long) -> Unit,
                             cancelled: () -> Boolean): File {
        val result = File(folder, "${movie.digest}.mp4")
        val partial = File(folder, "${movie.digest}.partial")
        if (result.isFile && Digest.sha256Hex(result) == movie.digest) {
            Frames.writeFrame(channel.output, JsonPrimitive(movie.size))
            Frames.writeFrame(channel.output, JsonPrimitive("verified"))
            return result
        }
        if (partial.length() > movie.size) partial.delete()
        var count = partial.length()
        Frames.writeFrame(channel.output, JsonPrimitive(count))
        progress(count, movie.size)
        val buf = ByteArray(Frames.BLOCK)
        java.io.FileOutputStream(partial, true).use { out ->
            while (count < movie.size) {
                if (cancelled()) throw CancelledException()
                val n = channel.input.read(buf, 0, minOf(buf.size.toLong(), movie.size - count).toInt())
                if (n < 0) throw java.io.EOFException()
                out.write(buf, 0, n)
                count += n
                progress(count, movie.size)
            }
        }
        if (Digest.sha256Hex(partial) != movie.digest) {
            partial.delete()
            throw ProtocolException("damaged")
        }
        if (!partial.renameTo(result)) {
            result.delete()
            if (!partial.renameTo(result)) throw ProtocolException("Could not save the video")
        }
        runCatching { Frames.writeFrame(channel.output, JsonPrimitive("verified")) }
        return result
    }
}

private inline fun <reified T> Json.Default.encodeToJsonElement(value: T): JsonElement =
    Json.encodeToJsonElement(kotlinx.serialization.serializer(), value)
