package io.github.prodataman.aidirector.core.render

import io.github.prodataman.aidirector.core.draft.Mark
import kotlin.math.round

/** Effects a phone video can use; every one but "cut" is rendered by FFmpeg exactly as the server does. */
val EFFECTS = listOf("cut", "pixel", "tiles", "slow", "fast")

/** One kept shot of the phone video, in order. [index] counts kept shots from 0. */
sealed interface Segment {
    val index: Int
    val frames: Int

    /** Rendered by Media3 Transformer straight from the source. */
    data class Plain(override val index: Int, override val frames: Int, val start: Double, val isVideo: Boolean) : Segment

    /** Rendered by FFmpeg to an intermediate clip first. */
    data class Effect(
        override val index: Int,
        override val frames: Int,
        val start: Double,
        val isVideo: Boolean,
        val effect: String,
    ) : Segment
}

/** Same rule as reel.py: round(30 × seconds) with Python's half-to-even rounding, 1..1800 frames. */
fun framesFor(seconds: Double): Int {
    val frames = round(30 * seconds).toInt()
    require(frames in 1..1800) { "A shot must be 1 to 1800 frames, not $frames" }
    return frames
}

fun plan(marks: List<Mark>): List<Segment> = marks.filter { it.keep }.mapIndexed { i, m ->
    val frames = framesFor(m.seconds)
    if (m.effect == "cut") Segment.Plain(i, frames, m.start, m.isVideo)
    else Segment.Effect(i, frames, m.start, m.isVideo, m.effect)
}
