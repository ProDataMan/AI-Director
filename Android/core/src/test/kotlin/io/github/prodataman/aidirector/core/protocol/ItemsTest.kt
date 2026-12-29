package io.github.prodataman.aidirector.core.protocol

import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class ItemsTest {
    private val digest = "a".repeat(64)

    @Test
    fun acceptsValidNames() {
        Item(digest, "001.mp4", 5).check()
        Item(digest, "025.jpg", 5).check()
        Item(digest, "reference.bin", 5).check()
        Item(digest, "shots.json", 65536).check()
    }

    @Test
    fun rejectsInvalidItems() {
        listOf(
            Item(digest, "026.mp4", 5), Item(digest, "000.jpg", 5), Item(digest, "001.3gp", 5),
            Item(digest, "shots.json", 65537), Item(digest, "001.mp4", 0), Item("A".repeat(64), "001.mp4", 5),
            Item(digest, "001.mp4", 68_719_476_737),
        ).forEach { item -> assertThrows(item.toString(), ProtocolException::class.java) { item.check() } }
    }

    @Test
    fun movieLimitIsFourGiB() {
        Movie(digest, 4_294_967_296).check()
        assertThrows(ProtocolException::class.java) { Movie(digest, 4_294_967_297).check() }
    }

    @Test
    fun encodesKeysAlphabetically() {
        assertTrue(Json.encodeToString(Item(digest, "001.mp4", 5)).startsWith("""{"digest":"""))
    }
}
