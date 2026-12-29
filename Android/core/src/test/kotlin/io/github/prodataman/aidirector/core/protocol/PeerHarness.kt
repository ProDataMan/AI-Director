package io.github.prodataman.aidirector.core.protocol

import java.io.File
import java.net.Socket
import java.util.concurrent.TimeUnit
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import org.junit.Assume.assumeTrue

/** Runs Reels/android_peer_check.py (the real linux_peer) under a PSK-capable Python. */
object PeerHarness {
    val python: String = System.getenv("PEER_PYTHON") ?: "python3.13"
    private val reels = File(System.getenv("REELS_DIR") ?: "../../Reels")

    fun requirePsk() {
        val ok = runCatching {
            ProcessBuilder(python, "-c", "import ssl,sys; sys.exit(0 if ssl.HAS_PSK else 1)").start().waitFor() == 0
        }.getOrDefault(false)
        // On CI a missing PSK Python must fail, never silently skip the byte-compatibility check.
        if (System.getenv("CI") != null) check(ok) { "$python lacks ssl.HAS_PSK" }
        assumeTrue("$python lacks ssl.HAS_PSK", ok)
    }

    fun fixture(folder: File, large: Boolean = false) {
        val args = mutableListOf(python, "android_peer_check.py", "fixture", folder.path)
        if (large) args += "--large"
        val p = ProcessBuilder(args).directory(reels).inheritIO().start()
        check(p.waitFor(60, TimeUnit.SECONDS) && p.exitValue() == 0) { "fixture failed" }
    }

    class Server(val process: Process, val port: Int) {
        fun connect(): Socket = Socket("127.0.0.1", port).apply { soTimeout = 30_000 }
        fun result(): JsonObject {
            val lines = process.inputStream.bufferedReader().readLines()
            check(process.waitFor(30, TimeUnit.SECONDS))
            return Json.parseToJsonElement(lines.last()).jsonObject
        }
    }

    fun serve(root: File, key: ByteArray, mode: String, movies: List<String> = emptyList()): Server {
        val args = mutableListOf(python, "android_peer_check.py", "serve", "--root", root.path,
            "--key-hex", key.hex(), "--mode", mode)
        if (movies.isNotEmpty()) { args += "--movie"; args += movies }
        val p = ProcessBuilder(args).directory(reels).redirectError(ProcessBuilder.Redirect.INHERIT).start()
        val first = StringBuilder()
        while (true) {
            val c = p.inputStream.read()
            check(c >= 0) { "harness exited before listening" }
            if (c == '\n'.code) break
            first.append(c.toChar())
        }
        return Server(p, first.toString().removePrefix("PORT ").trim().toInt())
    }
}
