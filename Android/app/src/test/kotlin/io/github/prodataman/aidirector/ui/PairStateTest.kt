package io.github.prodataman.aidirector.ui

import io.github.prodataman.aidirector.net.Endpoint
import kotlinx.coroutines.awaitCancellation
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PairStateTest {
    @Test
    fun cancelResetsTheScreen() = runBlocking {
        val state = PairState()
        val job = state.run(this) { awaitCancellation() }
        delay(50)
        assertTrue(state.working)
        job.cancelAndJoin()
        assertFalse(state.working)
        assertEquals("Transfer cancelled", state.status)
    }

    @Test
    fun finishedRunShowsResult() = runBlocking {
        val state = PairState()
        state.run(this) { "Saved" }.join()
        assertFalse(state.working)
        assertEquals("Saved", state.status)
    }

    @Test
    fun chosenComputerFollowsNewPort() {
        val state = PairState()
        state.choose("AI Director Linux", Endpoint("192.168.1.5", 4000))
        state.update(listOf("AI Director Linux" to Endpoint("192.168.1.5", 4111)))
        assertEquals(Endpoint("192.168.1.5", 4111), state.endpoint)
        state.update(emptyList())
        assertEquals(Endpoint("192.168.1.5", 4111), state.endpoint)
    }
}
