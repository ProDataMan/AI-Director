package io.github.prodataman.aidirector.session

import io.github.prodataman.aidirector.core.draft.Draft
import io.github.prodataman.aidirector.core.draft.Mark
import io.github.prodataman.aidirector.core.protocol.Item
import java.io.File
import java.io.IOException
import io.github.prodataman.aidirector.core.pkg.PackageStager
import io.github.prodataman.aidirector.core.pkg.Shot
import io.github.prodataman.aidirector.core.pkg.ShotSource
import io.github.prodataman.aidirector.core.protocol.AuthException
import io.github.prodataman.aidirector.core.protocol.PskChannel
import io.github.prodataman.aidirector.core.protocol.Wire
import io.github.prodataman.aidirector.net.Connector
import io.github.prodataman.aidirector.net.Endpoint
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Stage → upload → always delete the staged copy. Success only after the server says "saved". */
class SendSession(
    private val stager: PackageStager,
    private val connector: Connector,
    private val inventory: (File) -> List<Item> = Wire::inventory,
) {
    /** [resolve] opens each kept mark's gallery item; it runs here, off the main thread. */
    suspend fun send(draft: Draft, resolve: (Mark) -> ShotSource, endpoint: Endpoint, key: ByteArray, progress: (Long, Long) -> Unit): Result<Long> =
        withContext(Dispatchers.IO) {
            val context = currentCoroutineContext()
            runCatching {
                val shots = draft.marks.filter { it.keep }.mapIndexed { i, m ->
                    val source = try { resolve(m) } catch (e: Exception) {
                        throw IOException("Shot ${i + 1} is no longer available. Pick it again or turn it off.", e)
                    }
                    Shot(source, m.start, m.seconds)
                }
                val folder = stager.stage(shots, brief = draft.brief)
                try {
                    val items = inventory(folder)
                    connector.connect(endpoint).useCancellable { socket ->
                        PskChannel.open(socket, key).use { Wire.upload(it, key, folder, items, progress) { !context.isActive } }
                    }
                } finally {
                    folder.deleteRecursively()
                }
            }
        }

    companion object {
        fun message(e: Throwable): String = when (e) {
            is AuthException -> "The key doesn't match this computer"
            is java.net.SocketTimeoutException -> "The computer stopped responding. Keep both devices awake and try again."
            is java.net.ConnectException -> "Couldn't reach the computer. Check it is receiving and on the same Wi-Fi."
            is io.github.prodataman.aidirector.core.protocol.CancelledException -> "Transfer cancelled"
            else -> e.message ?: e.javaClass.simpleName
        }
    }
}

/**
 * Runs blocking socket work so that cancelling the coroutine closes the socket at once, which makes a
 * read or write blocked on a stalled Wi-Fi link return. A plain invokeOnCompletion would wait for the
 * blocked call to finish first.
 */
suspend fun <T> java.net.Socket.useCancellable(block: (java.net.Socket) -> T): T = kotlinx.coroutines.coroutineScope {
    val socket = this@useCancellable
    val watcher = launch(kotlinx.coroutines.Dispatchers.IO) {
        try { kotlinx.coroutines.awaitCancellation() } finally { runCatching { socket.close() } }
    }
    try {
        kotlinx.coroutines.runInterruptible(kotlinx.coroutines.Dispatchers.IO) { socket.use(block) }
    } finally {
        watcher.cancel()
    }
}
