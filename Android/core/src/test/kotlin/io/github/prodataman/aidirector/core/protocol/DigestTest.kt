package io.github.prodataman.aidirector.core.protocol

import java.io.File
import java.security.MessageDigest
import kotlin.random.Random
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class DigestTest {
    @get:Rule val tmp = TemporaryFolder()

    @Test
    fun knownVector() {
        val f = tmp.newFile().apply { writeText("abc") }
        assertEquals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", Digest.sha256Hex(f))
    }

    @Test
    fun streamsLargeFile() {
        val bytes = Random(7).nextBytes(5 * 1024 * 1024 + 13)
        val f: File = tmp.newFile().apply { writeBytes(bytes) }
        assertEquals(MessageDigest.getInstance("SHA-256").digest(bytes).hex(), Digest.sha256Hex(f))
    }
}
