package io.github.prodataman.aidirector.session

import io.github.prodataman.aidirector.core.draft.Draft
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
import kotlinx.coroutines.withContext

/** Stage → upload → always delete the staged copy. Success only after the server says "saved". */
class SendSession(private val stager: PackageStager, private val connector: Connector) {
    /** [sources] are the kept marks' items, in timeline order. */
    suspend fun send(draft: Draft, sources: List<ShotSource>, endpoint: Endpoint, key: ByteArray, progress: (Long, Long) -> Unit): Result<Long> =
        withContext(Dispatchers.IO) {
            val context = currentCoroutineContext()
            runCatching {
                val kept = draft.marks.filter { it.keep }
                require(kept.size == sources.size) { "Some shots are unavailable" }
                val folder = stager.stage(kept.zip(sources) { m, s -> Shot(s, m.start, m.seconds) }, brief = draft.brief)
                try {
                    connector.connect(endpoint).use { socket ->
                        PskChannel.open(socket, key).use { Wire.upload(it, key, folder, progress) { !context.isActive } }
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
            else -> e.message ?: e.javaClass.simpleName
        }
    }
}
