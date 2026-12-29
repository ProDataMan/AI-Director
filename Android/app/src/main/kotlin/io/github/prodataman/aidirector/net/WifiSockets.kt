package io.github.prodataman.aidirector.net

import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import java.io.IOException
import java.net.InetSocketAddress
import java.net.Socket

/** Sockets bound to the Wi-Fi network so a transfer never falls back to cellular. */
class WifiSockets(context: Context) : Connector {
    private val cm = context.getSystemService(ConnectivityManager::class.java)

    override fun connect(e: Endpoint): Socket {
        @Suppress("DEPRECATION")
        val wifi = cm.allNetworks.firstOrNull { cm.getNetworkCapabilities(it)?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true }
            ?: throw IOException("Connect to Wi-Fi first")
        val socket = wifi.socketFactory.createSocket()
        try {
            socket.connect(InetSocketAddress(e.host, e.port), 15_000)
            socket.soTimeout = 90_000
        } catch (x: IOException) {
            socket.close(); throw x
        }
        return socket
    }
}
