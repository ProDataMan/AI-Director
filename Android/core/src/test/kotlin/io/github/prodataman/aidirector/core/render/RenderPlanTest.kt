package io.github.prodataman.aidirector.core.render

import io.github.prodataman.aidirector.core.draft.Mark
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class RenderPlanTest {
    private fun video(seconds: Double, effect: String = "cut", keep: Boolean = true, start: Double = 0.0) =
        Mark("content://v", true, 90.0, keep, start, seconds, effect)

    @Test fun framesAreThirtyPerSecond() {
        assertEquals(45, plan(listOf(video(1.5))).single().frames)
    }

    @Test fun framesRoundLikePython() {
        // Python's round() is half-to-even: round(4.5) == 4, round(5.5) == 6.
        assertEquals(4, plan(listOf(video(4.5 / 30))).single().frames)
        assertEquals(6, plan(listOf(video(5.5 / 30))).single().frames)
    }

    @Test fun droppedMarksAreSkipped() {
        val segments = plan(listOf(video(1.0), video(1.0, keep = false), video(2.0)))
        assertEquals(listOf(0, 1), segments.map { it.index })
        assertEquals(listOf(30, 60), segments.map { it.frames })
    }

    @Test fun cutIsPlainAndOthersAreEffects() {
        val segments = plan(listOf(video(1.0, start = 2.0), video(1.0, "pixel")))
        assertEquals(Segment.Plain(0, 30, 2.0, true), segments[0])
        assertEquals(Segment.Effect(1, 30, 0.0, true, "pixel"), segments[1])
    }

    @Test fun tooLongThrows() {
        assertThrows(IllegalArgumentException::class.java) { plan(listOf(video(61.0))) }
    }
}
