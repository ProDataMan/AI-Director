package io.github.prodataman.aidirector.store

import android.content.ContentValues
import android.content.Context
import android.provider.MediaStore
import java.io.File

/** Finished videos in app-private storage. They reach the gallery only when the user taps Save. */
class FinishedStore(private val dir: File) {
    fun list(): List<File> = dir.listFiles { f -> f.isFile && f.name.endsWith(".mp4") }.orEmpty().sortedByDescending { it.lastModified() }

    fun look(f: File): String? = File(dir, f.nameWithoutExtension + ".look").takeIf { it.isFile }?.readText()

    fun delete(f: File) {
        f.delete()
        File(dir, f.nameWithoutExtension + ".look").delete()
    }

    fun discardPartials() = dir.listFiles { f -> f.name.endsWith(".partial") }.orEmpty().forEach { it.delete() }

    fun saveToGallery(context: Context, f: File) {
        val resolver = context.contentResolver
        val values = ContentValues().apply {
            put(MediaStore.Video.Media.DISPLAY_NAME, "AI Director ${f.nameWithoutExtension.take(8)}.mp4")
            put(MediaStore.Video.Media.MIME_TYPE, "video/mp4")
            put(MediaStore.Video.Media.RELATIVE_PATH, "Movies/AI Director")
            put(MediaStore.Video.Media.IS_PENDING, 1)
        }
        val uri = resolver.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, values) ?: throw java.io.IOException("Could not save to the gallery")
        try {
            resolver.openOutputStream(uri)!!.use { out -> f.inputStream().use { it.copyTo(out, 1 shl 20) } }
            resolver.update(uri, ContentValues().apply { put(MediaStore.Video.Media.IS_PENDING, 0) }, null, null)
        } catch (e: Exception) {
            resolver.delete(uri, null, null); throw e
        }
    }
}
