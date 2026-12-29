package io.github.prodataman.aidirector.net

import android.content.Context
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.net.wifi.WifiManager
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import java.net.Inet4Address

const val UPLOAD_SERVICE = "_reeldirector._tcp"
const val RETURN_SERVICE = "_reelreturn._tcp"

/** Browses the LAN for AI Director services (Avahi on Linux, Bonjour on Mac). Resolves one service at a time. */
class Discovery(private val context: Context) {
    fun browse(service: String): Flow<List<Pair<String, Endpoint>>> = callbackFlow {
        val nsd = context.getSystemService(NsdManager::class.java)
        val lock = context.getSystemService(WifiManager::class.java).createMulticastLock("ai-director").apply { setReferenceCounted(false); acquire() }
        val found = linkedMapOf<String, Endpoint>()
        val pending = ArrayDeque<NsdServiceInfo>()
        var resolving = false
        fun next() {
            if (resolving) return
            val info = pending.removeFirstOrNull() ?: return
            resolving = true
            @Suppress("DEPRECATION")
            nsd.resolveService(info, object : NsdManager.ResolveListener {
                override fun onResolveFailed(s: NsdServiceInfo, code: Int) { resolving = false; next() }
                override fun onServiceResolved(s: NsdServiceInfo) {
                    @Suppress("DEPRECATION") val host = s.host
                    if (host is Inet4Address && Endpoint.isPrivate(host.hostAddress ?: "")) {
                        found[s.serviceName] = Endpoint(host.hostAddress!!, s.port)
                        trySend(found.toList())
                    }
                    resolving = false; next()
                }
            })
        }
        val listener = object : NsdManager.DiscoveryListener {
            override fun onDiscoveryStarted(type: String) {}
            override fun onDiscoveryStopped(type: String) {}
            override fun onStartDiscoveryFailed(type: String, code: Int) { close() }
            override fun onStopDiscoveryFailed(type: String, code: Int) {}
            override fun onServiceFound(s: NsdServiceInfo) { pending.addLast(s); next() }
            override fun onServiceLost(s: NsdServiceInfo) { found.remove(s.serviceName); trySend(found.toList()) }
        }
        trySend(emptyList())
        nsd.discoverServices(service, NsdManager.PROTOCOL_DNS_SD, listener)
        awaitClose { runCatching { nsd.stopServiceDiscovery(listener) }; lock.release() }
    }
}
