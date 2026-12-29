package io.github.prodataman.aidirector.session

import io.github.prodataman.aidirector.core.protocol.PskChannel
import io.github.prodataman.aidirector.core.protocol.Wire
import io.github.prodataman.aidirector.net.Connector
import io.github.prodataman.aidirector.net.Endpoint
import java.io.File
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withContext

/** Receives one finished video (return-v1) or up to four looks (review-v1) into the Finished folder. */
class ReceiveSession(private val folder: File, private val connector: Connector) {
    suspend fun receive(endpoint: Endpoint, key: ByteArray, looks: Boolean, progress: (Long, Long) -> Unit): Result<List<File>> =
        withContext(Dispatchers.IO) {
            val context = currentCoroutineContext()
            runCatching {
                connector.connect(endpoint).useCancellable { socket ->
                    PskChannel.open(socket, key).use { ch ->
                        if (looks) Wire.review(ch, key, folder, progress) { !context.isActive }.map { it.second }
                        else listOf(Wire.download(ch, key, folder, progress) { !context.isActive })
                    }
                }
            }
        }
}
