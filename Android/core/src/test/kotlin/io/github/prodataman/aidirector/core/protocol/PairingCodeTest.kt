package io.github.prodataman.aidirector.core.protocol

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertNull
import org.junit.Test

class PairingCodeTest {
    @Test
    fun parsesQrPayload() {
        assertArrayEquals(ByteArray(16) { it.toByte() }, PairingCode.parse("ReelDirector-v1:AAECAwQFBgcICQoLDA0ODw=="))
    }

    @Test
    fun parsesBareTypedKey() {
        assertArrayEquals(ByteArray(16) { it.toByte() }, PairingCode.parse("  AAECAwQFBgcICQoLDA0ODw==\n"))
    }

    @Test
    fun rejectsShortKey() {
        assertNull(PairingCode.parse("ReelDirector-v1:AAECAwQFBgcICQoLDA0O"))
    }

    @Test
    fun rejectsGarbage() {
        assertNull(PairingCode.parse("garbage"))
    }
}
