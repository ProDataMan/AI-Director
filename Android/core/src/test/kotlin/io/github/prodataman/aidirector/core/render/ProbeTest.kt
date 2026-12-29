package io.github.prodataman.aidirector.core.render

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class ProbeTest {
    private fun fixture(name: String) = Probe.parse(
        requireNotNull(javaClass.getResource("/probe/$name.json")).readText()
    )

    @Test fun detectsHlgAndPq() {
        assertTrue(fixture("hlg").hdr)
        assertTrue(fixture("pq").hdr)
        assertFalse(fixture("sixty").hdr)
    }

    @Test fun readsRotation() {
        assertEquals(270, fixture("rotated").rotation)
        assertEquals(0, fixture("sixty").rotation)
    }

    @Test fun readsSixtyAndVfr() {
        val sixty = fixture("sixty")
        assertEquals(60.0, sixty.fps, 1e-9)
        assertFalse(sixty.variableRate)
        val vfr = fixture("vfr")
        assertTrue(vfr.variableRate)
        assertEquals(225.0 / 11, vfr.fps, 1e-9)
    }

    @Test fun readsSizeCodecAndDuration() {
        val hlg = fixture("hlg")
        assertEquals(1920, hlg.width)
        assertEquals(1080, hlg.height)
        assertEquals("hevc", hlg.codec)
        assertEquals(1.0, hlg.duration, 0.05)
        assertTrue(hlg.hasAudio)
    }

    @Test fun photoHasNoAudio() {
        val photo = fixture("photo")
        assertFalse(photo.hasAudio)
        assertEquals("mjpeg", photo.codec)
        assertFalse(fixture("silent").hasAudio)
    }

    @Test fun skipsAttachedPicture() {
        assertEquals("h264", fixture("covered").codec)
        val e = assertThrows(IllegalArgumentException::class.java) { fixture("cover") }
        assertEquals("No video", e.message)
    }
}
