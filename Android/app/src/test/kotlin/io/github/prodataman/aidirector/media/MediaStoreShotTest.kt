package io.github.prodataman.aidirector.media

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class MediaStoreShotTest {
    @Test
    fun acceptsOnlyMp4MovM4vVideos() {
        assertTrue(canSend("VID_1.mp4", true))
        assertTrue(canSend("clip.MOV", true))
        assertFalse(canSend("x.3gp", true))
        assertFalse(canSend("noextension", true))
        assertTrue(canSend("IMG.heic", false))
    }

    @Test
    fun unreadablePicksAreCountedNotFatal() {
        val (marks, failed) = collectMarks(listOf("a", "bad", "c")) { u ->
            if (u == "bad") throw SecurityException("no") else io.github.prodataman.aidirector.core.draft.Mark.create(u, false, 0.0)
        }
        assertEquals(listOf("a", "c"), marks.map { it.uri })
        assertEquals(1, failed)
    }
}
