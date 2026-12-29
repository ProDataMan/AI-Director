package io.github.prodataman.aidirector.core.draft

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class DraftStoreTest {
    @get:Rule val tmp = TemporaryFolder()

    @Test
    fun savesAndListsNewestFirst() {
        val store = DraftStore(tmp.root)
        val old = Draft("a", "Old", listOf(Mark.create("u1", true, 4.0)), brief = "sun", modified = 1)
        val new = Draft("b", "New", emptyList(), modified = 2)
        store.save(old); store.save(new)
        assertEquals(listOf(new, old), store.list())
        assertEquals(0, store.unreadable)
    }

    @Test
    fun skipsAndCountsCorruptFiles() {
        val store = DraftStore(tmp.root)
        store.save(Draft("a", "Ok", emptyList(), modified = 1))
        File(tmp.root, "broken.json").writeText("{not json")
        assertEquals(1, store.list().size)
        assertEquals(1, store.unreadable)
    }

    @Test
    fun deletesById() {
        val store = DraftStore(tmp.root)
        store.save(Draft("a", "Ok", emptyList(), modified = 1))
        store.delete("a")
        assertEquals(emptyList<Draft>(), store.list())
    }
}
