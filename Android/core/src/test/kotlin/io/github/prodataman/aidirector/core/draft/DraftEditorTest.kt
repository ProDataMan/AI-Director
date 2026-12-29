package io.github.prodataman.aidirector.core.draft

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DraftEditorTest {
    private fun draft() = Draft("d1", "Trip", listOf(
        Mark.create("content://v/1", isVideo = true, duration = 10.0),
        Mark.create("content://p/2", isVideo = false, duration = 0.0),
        Mark.create("content://v/3", isVideo = true, duration = 2.0),
    ), modified = 1)

    @Test
    fun defaultsMatchShotKinds() {
        val d = draft()
        assertEquals(2.0, d.marks[1].seconds, 0.0)
        assertEquals(3.0, d.marks[0].seconds, 0.0)
        assertEquals(2.0, d.marks[2].seconds, 0.0)
    }

    @Test
    fun clampsVideoTrimToSource() {
        val e = DraftEditor(draft())
        e.trim(0, 9.95, 5.0)
        assertEquals(9.9, e.draft.marks[0].start, 1e-9)
        assertEquals(0.1, e.draft.marks[0].seconds, 1e-9)
        e.trim(0, -1.0, 0.0)
        assertEquals(0.0, e.draft.marks[0].start, 0.0)
        assertEquals(0.1, e.draft.marks[0].seconds, 1e-9)
    }

    @Test
    fun clampsPhotoDuration() {
        val e = DraftEditor(draft())
        e.trim(1, 4.0, 30.0)
        assertEquals(0.0, e.draft.marks[1].start, 0.0)
        assertEquals(10.0, e.draft.marks[1].seconds, 0.0)
        e.trim(1, 0.0, 0.1)
        assertEquals(0.5, e.draft.marks[1].seconds, 0.0)
    }

    @Test
    fun undoAndRedoMoves() {
        val e = DraftEditor(draft())
        e.move(0, 2)
        assertEquals(listOf("content://p/2", "content://v/3", "content://v/1"), e.draft.marks.map { it.uri })
        assertTrue(e.undo())
        assertEquals("content://v/1", e.draft.marks[0].uri)
        assertTrue(e.redo())
        assertEquals("content://v/1", e.draft.marks[2].uri)
        assertTrue(e.undo())
        e.setKeep(1, false)
        assertFalse(e.redo())
        assertFalse(DraftEditor(draft()).undo())
    }

    @Test
    fun keptExcludesDropped() {
        val e = DraftEditor(draft())
        e.setKeep(1, false)
        assertEquals(listOf("content://v/1", "content://v/3"), e.kept().map { it.uri })
    }

    @Test
    fun blankBriefIsCleared() {
        val e = DraftEditor(draft())
        e.setBrief("sunset")
        assertEquals("sunset", e.draft.brief)
        e.setBrief("   ")
        assertEquals(null, e.draft.brief)
    }

    @Test
    fun setEffectRejectsUnknown() {
        val e = DraftEditor(draft())
        assertEquals("cut", e.draft.marks[0].effect)
        e.setEffect(0, "pixel")
        assertEquals("pixel", e.draft.marks[0].effect)
        org.junit.Assert.assertThrows(IllegalArgumentException::class.java) { e.setEffect(0, "fade") }
        assertTrue(e.undo())
        assertEquals("cut", e.draft.marks[0].effect)
    }

    @Test
    fun mutedAndFadesAreUndoable() {
        val e = DraftEditor(draft())
        assertFalse(e.draft.muted)
        assertFalse(e.draft.fades)
        e.setMuted(true)
        e.setFades(true)
        assertTrue(e.draft.muted && e.draft.fades)
        assertTrue(e.undo())
        assertFalse(e.draft.fades)
    }
}
