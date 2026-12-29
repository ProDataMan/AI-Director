package io.github.prodataman.aidirector.render

import android.content.Context
import android.os.ParcelFileDescriptor
import java.io.File
import java.io.IOException

/** JNI posix_spawn: one child at a time; [cancel] kills the running one. */
object Spawn {
    init { System.loadLibrary("spawn") }

    /** Returns `[exitCode, signal]`; exitCode is -1 when killed by a signal or not started. */
    @JvmStatic external fun run(argv: Array<String>, env: Array<String>, fds: IntArray, outFd: Int, timeoutMs: Long): IntArray
    @JvmStatic external fun cancel()
    /** The last 8 KiB of the previous run's stderr. */
    @JvmStatic external fun lastError(): String
}

/** Runs the bundled LGPL ffmpeg and ffprobe, which the installer unpacks into nativeLibraryDir. */
class Ffmpeg(context: Context) {
    private val dir = context.applicationInfo.nativeLibraryDir
    private val scratch = context.cacheDir
    private val env = arrayOf("LD_LIBRARY_PATH=$dir", "TMPDIR=${context.cacheDir}")

    /** Runs ffmpeg with [fds] as fd:3, fd:4…; returns its stderr, throws [IOException] with the tail on failure. */
    fun ffmpeg(args: List<String>, fds: List<ParcelFileDescriptor> = emptyList(), timeoutMs: Long = 600_000): String =
        run("libffmpeg_exec.so", listOf("-nostdin", "-hide_banner") + args, fds, null, timeoutMs)

    /** ffprobe JSON for the file behind [fd]. */
    fun ffprobeJson(fd: ParcelFileDescriptor): String =
        stdout("libffprobe_exec.so", listOf("-v", "error", "-show_streams", "-show_format", "-of", "json", "fd:3"), listOf(fd))

    /** `ffmpeg -version`: the version line and the configure flags. */
    fun version(): String = stdout("libffmpeg_exec.so", listOf("-version"), emptyList())

    private fun stdout(exe: String, args: List<String>, fds: List<ParcelFileDescriptor>): String {
        val out = File.createTempFile("ffout", ".txt", scratch)
        try {
            ParcelFileDescriptor.open(out, ParcelFileDescriptor.MODE_WRITE_ONLY).use { pfd -> run(exe, args, fds, pfd, 60_000) }
            return out.readText()
        } finally {
            out.delete()
        }
    }

    private fun run(exe: String, args: List<String>, fds: List<ParcelFileDescriptor>, out: ParcelFileDescriptor?, timeoutMs: Long): String =
        synchronized(Spawn) {
            val argv = (listOf("$dir/$exe") + args).toTypedArray()
            val (code, signal) = Spawn.run(argv, env, fds.map { it.fd }.toIntArray(), out?.fd ?: -1, timeoutMs).let { it[0] to it[1] }
            val err = Spawn.lastError()
            if (code != 0) throw IOException(if (signal != 0) "Stopped (signal $signal)\n$err" else "Exit $code\n$err")
            err
        }
}
