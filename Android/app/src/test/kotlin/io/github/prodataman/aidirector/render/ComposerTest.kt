package io.github.prodataman.aidirector.render

import androidx.media3.effect.FrameDropEffect
import androidx.media3.effect.Presentation
import androidx.media3.effect.RgbMatrix
import androidx.media3.transformer.Composition
import io.github.prodataman.aidirector.core.render.Segment
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ComposerTest {
    private val video = Segment.Plain(0, 45, 1.25, true) to "content://v/1"
    private val photo = Segment.Plain(1, 60, 0.0, false) to "content://p/2"

    private fun items(c: Composition) = c.sequences.single().editedMediaItems

    @Test fun clipsVideoToMarks() {
        val clip = items(compose(listOf(video), muted = false, fades = false, hdr = false))[0].mediaItem.clippingConfiguration
        assertEquals(1_250_000L, clip.startPositionUs)
        assertEquals(2_750_000L, clip.endPositionUs)
    }

    @Test fun holdsPhotos() {
        val item = items(compose(listOf(video, photo), muted = false, fades = false, hdr = false))[1]
        assertEquals(2_000_000L, item.durationUs)
        assertEquals(30, item.frameRate)
    }

    @Test fun everyItemIsCroppedToVerticalAtThirty() {
        for (item in items(compose(listOf(video, photo), muted = false, fades = false, hdr = false))) {
            val effects = item.effects.videoEffects
            assertTrue(effects.any { it is Presentation })
            assertTrue(effects.any { it is FrameDropEffect })
        }
    }

    @Test fun audioIsForcedUnlessMuted() {
        val loud = compose(listOf(video, photo), muted = false, fades = false, hdr = false)
        assertTrue(loud.sequences.single().forceAudioTrack)
        assertFalse(items(loud)[0].removeAudio)
    }

    @Test fun mutedRemovesAudio() {
        val quiet = compose(listOf(video, photo), muted = true, fades = false, hdr = false)
        assertTrue(items(quiet).all { it.removeAudio })
        assertFalse(quiet.sequences.single().forceAudioTrack)
    }

    @Test fun fadesAddOneTimelineEffect() {
        assertTrue(compose(listOf(video), muted = false, fades = false, hdr = false).effects.videoEffects.isEmpty())
        val faded = compose(listOf(video, photo), muted = false, fades = true, hdr = false)
        val fade = faded.effects.videoEffects.single() as RgbMatrix
        assertEquals(0f, fade.getMatrix(0, false)[0], 1e-3f)
        assertEquals(1f, fade.getMatrix(750_000, false)[0], 1e-3f)
        assertEquals(0f, fade.getMatrix(1_500_000, false)[0], 1e-3f)
    }

    @Test fun hdrTurnsOnToneMapping() {
        assertEquals(Composition.HDR_MODE_TONE_MAP_HDR_TO_SDR_USING_OPEN_GL,
            compose(listOf(video), muted = false, fades = false, hdr = true).hdrMode)
        assertEquals(Composition.HDR_MODE_KEEP_HDR,
            compose(listOf(video), muted = false, fades = false, hdr = false).hdrMode)
    }
}
