package io.github.prodataman.aidirector.render

import android.os.ParcelFileDescriptor
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.io.IOException

@RunWith(AndroidJUnit4::class)
class NativeDeviceTest {
    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val ff = Ffmpeg(context)

    @Test fun versionRuns() {
        val v = ff.version()
        assertTrue(v, v.startsWith("ffmpeg version 9.1"))
        assertTrue(v, v.contains("--disable-network"))
        assertFalse(v, v.contains("enable-gpl"))
        assertFalse(v, v.contains("enable-nonfree"))
    }

    @Test fun probesInheritedFd() {
        val clip = File(context.cacheDir, "probe-test.mp4")
        ff.ffmpeg(listOf("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=1", "-c:v", "mpeg4", "-y", clip.path))
        val json = ParcelFileDescriptor.open(clip, ParcelFileDescriptor.MODE_READ_ONLY).use { ff.ffprobeJson(it) }
        clip.delete()
        assertTrue(json, json.contains("\"width\": 1080"))
    }

    @Test fun failureCarriesStderr() {
        val e = runCatching { ff.ffmpeg(listOf("-i", "/no/such/file")) }.exceptionOrNull()
        assertTrue(e is IOException)
        assertTrue(e!!.message, e.message!!.contains("No such file"))
    }

    @Test fun cancelStopsARunningChild() {
        val t = Thread { Thread.sleep(500); Spawn.cancel() }.apply { start() }
        val e = runCatching {
            ff.ffmpeg(listOf("-re", "-f", "lavfi", "-i", "testsrc2=d=30", "-f", "null", "-"))
        }.exceptionOrNull()
        t.join()
        assertTrue(e?.message, e?.message?.startsWith("Stopped (signal 9)") == true)
    }
}
