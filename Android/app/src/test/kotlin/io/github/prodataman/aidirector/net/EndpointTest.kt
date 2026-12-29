package io.github.prodataman.aidirector.net

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class EndpointTest {
    @Test
    fun acceptsPrivateLanAddresses() {
        assertEquals(Endpoint("192.168.1.20", 5000), Endpoint.parse("192.168.1.20:5000"))
        assertEquals(Endpoint("10.0.0.1", 65535), Endpoint.parse(" 10.0.0.1:65535 "))
        assertEquals(Endpoint("172.31.255.1", 80), Endpoint.parse("172.31.255.1:80"))
    }

    @Test
    fun rejectsEverythingElse() {
        listOf("8.8.8.8:5000", "10.0.0.1:0", "10.0.0.1:65536", "172.32.0.1:80", "192.168.1:80",
            "192.168.1.300:80", "laptop.local:80", "192.168.1.20", "").forEach { assertNull(it, Endpoint.parse(it)) }
    }
}
