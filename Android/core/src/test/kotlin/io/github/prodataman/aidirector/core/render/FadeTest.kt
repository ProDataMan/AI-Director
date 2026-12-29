package io.github.prodataman.aidirector.core.render

import org.junit.Assert.assertEquals
import org.junit.Test

class FadeTest {
    private val frame = 1_000_000L / 30
    private val shot = 60 * frame

    @Test fun startsBlack() = assertEquals(0f, Fade.brightness(0, shot), 1e-3f)
    @Test fun halfwayAtFrameFour() = assertEquals(0.5f, Fade.brightness(4 * frame, shot), 1e-3f)
    @Test fun fullMidShot() = assertEquals(1f, Fade.brightness(30 * frame, shot), 1e-3f)
    @Test fun endsBlack() = assertEquals(0f, Fade.brightness(59 * frame, shot), 1e-3f)
    @Test fun shortShotNeverExceedsOne() = assertEquals(0.5f, Fade.brightness(4 * frame, 9 * frame), 1e-3f)
}

class FadeTimelineTest {
    private val frame = 1_000_000L / 30

    @Test fun findsTheShotForEachTime() {
        val shots = listOf(30 * frame, 60 * frame)
        assertEquals(0f, Fade.timeline(0, shots), 1e-3f)
        assertEquals(0f, Fade.timeline(29 * frame, shots), 1e-3f)
        assertEquals(0f, Fade.timeline(30 * frame + 1, shots), 1e-3f)
        assertEquals(1f, Fade.timeline(60 * frame, shots), 1e-3f)
        assertEquals(0f, Fade.timeline(200 * frame, shots), 1e-3f)
    }
}
