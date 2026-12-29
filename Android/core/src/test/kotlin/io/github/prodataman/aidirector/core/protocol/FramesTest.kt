package io.github.prodataman.aidirector.core.protocol

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class FramesTest {
    @Test
    fun roundTripsLengthPrefixedJson() {
        val out = ByteArrayOutputStream()
        val value = buildJsonObject { put("a", 1) }
        Frames.writeFrame(out, value)
        assertArrayEquals(byteArrayOf(0, 0, 0, 7) + """{"a":1}""".toByteArray(), out.toByteArray())
        assertEquals(value, Frames.readFrame(ByteArrayInputStream(out.toByteArray())))
    }

    @Test
    fun rejectsEmptyFrame() {
        assertThrows(ProtocolException::class.java) { Frames.readFrame(ByteArrayInputStream(byteArrayOf(0, 0, 0, 0))) }
    }

    @Test
    fun rejectsOversizeFrame() {
        val header = byteArrayOf(0, 1, 0, 1) // 65537
        assertThrows(ProtocolException::class.java) { Frames.readFrame(ByteArrayInputStream(header)) }
    }

    @Test
    fun readsStringFrame() {
        val out = ByteArrayOutputStream()
        Frames.writeFrame(out, JsonPrimitive("saved"))
        assertEquals(JsonPrimitive("saved"), Frames.readFrame(ByteArrayInputStream(out.toByteArray())))
    }
}
