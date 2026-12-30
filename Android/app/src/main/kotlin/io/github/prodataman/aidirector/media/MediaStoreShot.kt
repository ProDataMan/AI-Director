package io.github.prodataman.aidirector.media

import android.content.ContentResolver
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.ImageDecoder
import android.media.MediaMetadataRetriever
import android.net.Uri
import android.provider.OpenableColumns
import io.github.prodataman.aidirector.core.draft.Mark
import io.github.prodataman.aidirector.core.pkg.JpegEncoder
import io.github.prodataman.aidirector.core.pkg.ShotSource
import io.github.prodataman.aidirector.core.pkg.VIDEO_EXTENSIONS
import java.io.InputStream

/** Whether the server can take this item: videos must be MP4, MOV or M4V; any photo can be converted to JPEG. */
fun canSend(displayName: String, isVideo: Boolean): Boolean =
    !isVideo || displayName.substringAfterLast('.', "").lowercase() in VIDEO_EXTENSIONS

/** A gallery item read through its content URI. The original bytes are streamed, never copied into memory. */
class MediaStoreShot(
    private val resolver: ContentResolver,
    val uri: Uri,
    override val displayName: String,
    override val mimeType: String,
    override val isVideo: Boolean,
) : ShotSource {
    override fun open(): InputStream = resolver.openInputStream(uri) ?: throw java.io.FileNotFoundException(displayName)

    companion object {
        fun from(resolver: ContentResolver, uri: Uri): MediaStoreShot {
            val mime = resolver.getType(uri) ?: "application/octet-stream"
            val name = resolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
                if (c.moveToFirst()) c.getString(0) else null
            } ?: uri.lastPathSegment ?: "item"
            return MediaStoreShot(resolver, uri, name, mime, mime.startsWith("video/"))
        }
    }
}

/** Builds marks for picked items; unreadable ones are skipped and counted instead of crashing the app. */
fun <T> collectMarks(items: List<T>, mark: (T) -> Mark): Pair<List<Mark>, Int> {
    var failed = 0
    val marks = items.mapNotNull { runCatching { mark(it) }.getOrElse { failed++; null } }
    return marks to failed
}

/** Keeps read access to a photo-picker URI across restarts, and builds a Mark with the video's length. */
fun markFor(resolver: ContentResolver, uri: Uri, retriever: () -> MediaMetadataRetriever = ::MediaMetadataRetriever): Mark {
    runCatching { resolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) }
    val shot = MediaStoreShot.from(resolver, uri)
    val duration = if (shot.isVideo) {
        retriever().run {
            try {
                resolver.openFileDescriptor(uri, "r")?.use { setDataSource(it.fileDescriptor) }
                (extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION)?.toDoubleOrNull() ?: 0.0) / 1000.0
            } finally { release() }
        }
    } else 0.0
    return Mark.create(uri.toString(), shot.isVideo, duration)
}

/** HEIC, PNG and WebP photos become JPEG at quality 95, like the iPhone's export. */
object BitmapJpeg : JpegEncoder {
    override fun toJpeg(input: InputStream, out: java.io.OutputStream) {
        val bytes = input.readBytes()
        val bitmap = ImageDecoder.decodeBitmap(ImageDecoder.createSource(java.nio.ByteBuffer.wrap(bytes)))
        try {
            if (!bitmap.compress(Bitmap.CompressFormat.JPEG, 95, out)) throw java.io.IOException("Could not convert photo")
        } finally { bitmap.recycle() }
    }
}
