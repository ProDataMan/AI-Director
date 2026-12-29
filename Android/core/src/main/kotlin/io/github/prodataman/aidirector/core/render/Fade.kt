package io.github.prodataman.aidirector.core.render

/** Fade through black: each shot rises from black over its first frames and falls back over its last. */
object Fade {
    fun brightness(tUs: Long, durationUs: Long, frames: Int = 8): Float {
        val f = tUs * 30.0 / 1_000_000
        val n = durationUs * 30.0 / 1_000_000
        val level = minOf(f / frames, (n - 1 - f) / frames)
        return level.coerceIn(0.0, 1.0).toFloat()
    }
}
