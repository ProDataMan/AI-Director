package io.github.prodataman.aidirector.core.render

/** Copied from the `effects` dict in Reels/reel.py; FfmpegArgsTest keeps them identical. */
val REEL_FILTERS: Map<String, String> = mapOf(
    "cut" to "null",
    "pixel" to "split[a][b];[b]scale=36:64,scale=1080:1920:flags=neighbor[p];[a][p]overlay=enable='lt(n,6)'",
    "tiles" to "scale=540:960,split=4[a][b][c][d];[a][b]hstack[top];[c][d]hstack[bottom];[top][bottom]vstack",
    "slow" to "setpts=2*PTS",
    "fast" to "setpts=0.25*PTS",
)

private const val PREFIX =
    "setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,"
private const val SUFFIX = ",fps=30,format=yuv420p"

/** FFmpeg argv for one effect clip; the source is the inherited descriptor fd:3. */
fun effectArgs(seg: Segment.Effect, encoder: String, out: String): List<String> {
    val filter = REEL_FILTERS[seg.effect] ?: throw IllegalArgumentException("Unknown effect ${seg.effect}")
    val input = if (seg.isVideo) listOf("-ss", seg.start.toString()) else listOf("-loop", "1", "-framerate", "30")
    return input + listOf(
        "-i", "fd:3", "-an", "-vf", PREFIX + filter + SUFFIX,
        "-frames:v", seg.frames.toString(), "-c:v", encoder, "-b:v", "12M", "-y", out,
    )
}
