package io.github.prodataman.aidirector.core.pkg

import java.io.File
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.util.UUID
import kotlinx.serialization.Serializable
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.json.Json

/** A gallery item the stager can read. The Android app implements this over MediaStore. */
interface ShotSource {
    val isVideo: Boolean
    val displayName: String
    val mimeType: String
    fun open(): InputStream
}

/** Converts a non-JPEG photo (HEIC, PNG, WebP…) to JPEG at quality 95. */
fun interface JpegEncoder {
    fun toJpeg(input: InputStream, out: OutputStream)
}

data class Shot(val source: ShotSource, val start: Double, val seconds: Double)

/** A creative note for the desktop (directions.json); properties alphabetical so JSON keys sort. */
@Serializable
data class Cue(val offset: Double, val seconds: Double, val shot: Int, val suggestion: String)

class UnsupportedShotException(val index: Int, val displayName: String) :
    IOException("Can't be sent: $displayName is not MP4, MOV or M4V")

@Serializable
private data class Entry(val effect: String, val file: String, val seconds: Double, val start: Double)

@Serializable
private data class Brief(val text: String)

val VIDEO_EXTENSIONS = setOf("mp4", "mov", "m4v")

/**
 * Builds the folder the server expects, matching the iPhone's Transfer.stage: full originals named
 * 001… in timeline order, shots.json, directions.json, optional brief.json and reference.bin.
 */
class PackageStager(private val parent: File, private val jpeg: JpegEncoder) {
    fun stage(shots: List<Shot>, directions: List<Cue> = emptyList(), brief: String? = null, reference: ShotSource? = null): File {
        require(shots.size in 2..25) { "Choose 2 to 25 shots" }
        val folder = File(parent, "Reel-" + UUID.randomUUID())
        if (!folder.mkdirs()) throw IOException("Could not create a staging folder")
        try {
            val entries = shots.mapIndexed { i, shot ->
                val stem = "%03d".format(i + 1)
                val src = shot.source
                val name = if (src.isVideo) {
                    val ext = src.displayName.substringAfterLast('.', "").lowercase()
                    if (ext !in VIDEO_EXTENSIONS) throw UnsupportedShotException(i, src.displayName)
                    "$stem.$ext"
                } else "$stem.jpg"
                File(folder, name).outputStream().use { out ->
                    src.open().use { input ->
                        if (src.isVideo || src.mimeType == "image/jpeg") input.copyTo(out, 1 shl 20) else jpeg.toJpeg(input, out)
                    }
                }
                Entry("cut", name, shot.seconds, shot.start)
            }
            File(folder, "shots.json").writeText(Json.encodeToString(ListSerializer(Entry.serializer()), entries))
            File(folder, "directions.json").writeText(Json.encodeToString(ListSerializer(Cue.serializer()), directions))
            brief?.trim()?.takeIf { it.isNotEmpty() }?.let {
                File(folder, "brief.json").writeText(Json.encodeToString(Brief.serializer(), Brief(it)))
            }
            reference?.let { ref -> File(folder, "reference.bin").outputStream().use { out -> ref.open().use { it.copyTo(out, 1 shl 20) } } }
            return folder
        } catch (e: Throwable) {
            folder.deleteRecursively()
            throw e
        }
    }
}
