package io.github.prodataman.aidirector.net

import java.net.Socket

/** A server address on the private LAN. Only 10/8, 172.16/12 and 192.168/16 are accepted. */
data class Endpoint(val host: String, val port: Int) {
    override fun toString() = "$host:$port"

    companion object {
        fun isPrivate(host: String): Boolean {
            val o = host.split('.').map { it.toIntOrNull() ?: return false }
            if (o.size != 4 || o.any { it !in 0..255 }) return false
            return o[0] == 10 || (o[0] == 172 && o[1] in 16..31) || (o[0] == 192 && o[1] == 168)
        }

        fun parse(text: String): Endpoint? {
            val parts = text.trim().split(':')
            if (parts.size != 2 || !isPrivate(parts[0])) return null
            val port = parts[1].toIntOrNull()?.takeIf { it in 1..65535 } ?: return null
            return Endpoint(parts[0], port)
        }
    }
}

/** Opens a TCP socket to the server. The app's implementation binds it to Wi-Fi. */
fun interface Connector {
    fun connect(e: Endpoint): Socket
}
