package io.github.prodataman.aidirector.ui

import kotlinx.coroutines.awaitCancellation
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.io.IOException

class MakeStateTest {
    @Test fun cancelResets() = runBlocking {
        val state = MakeState()
        val job = state.run(this) { progress -> progress(0.3f); awaitCancellation() }
        delay(50)
        assertTrue(state.working)
        assertEquals(0.3f, state.progress, 0f)
        job.cancelAndJoin()
        assertFalse(state.working)
        assertNull(state.result)
        assertEquals("Cancelled", state.status)
    }

    @Test fun successKeepsResult() = runBlocking {
        val state = MakeState()
        val file = File("out.mp4")
        state.run(this) { Result.success(file) }.join()
        assertFalse(state.working)
        assertEquals(file, state.result)
        assertEquals("Your video is ready", state.status)
    }

    @Test fun failureShowsMessage() = runBlocking {
        val state = MakeState()
        state.run(this) { Result.failure(IOException("Shot 2 can't be read.")) }.join()
        assertFalse(state.working)
        assertNull(state.result)
        assertEquals("Shot 2 can't be read.", state.status)
    }
}
