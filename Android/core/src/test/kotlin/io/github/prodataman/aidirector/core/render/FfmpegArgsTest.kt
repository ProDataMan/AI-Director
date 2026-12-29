package io.github.prodataman.aidirector.core.render

import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.File

class FfmpegArgsTest {
    @Test fun filtersMatchReelPy() {
        val reel = File(requireNotNull(System.getenv("REELS_DIR")), "reel.py").readText()
        val block = Regex("""effects = \{(.*?)\n\}""", RegexOption.DOT_MATCHES_ALL).find(reel)!!.groupValues[1]
        val server = Regex(""""(\w+)": "(.*)",?\s*$""", RegexOption.MULTILINE).findAll(block)
            .associate { it.groupValues[1] to it.groupValues[2] }
        for (key in listOf("cut", "pixel", "tiles", "slow", "fast")) {
            assertEquals(key, server.getValue(key), REEL_FILTERS.getValue(key))
        }
        assertEquals(EFFECTS.toSet(), REEL_FILTERS.keys)
    }

    @Test fun videoArgs() {
        assertEquals(
            listOf(
                "-ss", "1.25", "-i", "fd:3", "-an", "-vf",
                "setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1," +
                    "setpts=2*PTS,fps=30,format=yuv420p",
                "-frames:v", "45", "-c:v", "h264_mediacodec", "-b:v", "12M", "-y", "/c/001.mp4",
            ),
            effectArgs(Segment.Effect(0, 45, 1.25, true, "slow"), "h264_mediacodec", "/c/001.mp4"),
        )
    }

    @Test fun photoArgs() {
        val args = effectArgs(Segment.Effect(2, 60, 0.0, false, "pixel"), "h264_mediacodec", "/c/003.mp4")
        assertEquals(listOf("-loop", "1", "-framerate", "30", "-i", "fd:3"), args.take(6))
        assertEquals("60", args[args.indexOf("-frames:v") + 1])
    }
}
