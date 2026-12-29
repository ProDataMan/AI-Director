package io.github.prodataman.aidirector.render

import android.content.Context
import androidx.media3.common.MediaItem
import androidx.media3.common.MimeTypes
import androidx.media3.effect.FrameDropEffect
import androidx.media3.effect.Presentation
import androidx.media3.effect.RgbMatrix
import androidx.media3.transformer.Composition
import androidx.media3.transformer.EditedMediaItem
import androidx.media3.transformer.EditedMediaItemSequence
import androidx.media3.transformer.Effects
import androidx.media3.transformer.Transformer
import io.github.prodataman.aidirector.core.render.Fade
import io.github.prodataman.aidirector.core.render.Segment

const val WIDTH = 1080
const val HEIGHT = 1920
const val FPS = 30

fun frameUs(frames: Int): Long = frames * 1_000_000L / FPS

/**
 * The basic phone video: every shot cropped to fill 1080 × 1920 at 30 fps, played in order.
 * [items] pairs each segment with the URI to read (an effect clip has already been rendered to a file).
 */
fun compose(items: List<Pair<Segment.Plain, String>>, muted: Boolean, fades: Boolean, hdr: Boolean): Composition {
    val edited = items.map { (seg, uri) -> edit(seg, uri, muted) }
    // Force an audio track so photos and silent clips get silence instead of ending the audio early.
    val sequence = EditedMediaItemSequence.Builder(edited)
        .experimentalSetForceAudioTrack(!muted)
        .build()
    val builder = Composition.Builder(sequence)
        .setHdrMode(if (hdr) Composition.HDR_MODE_TONE_MAP_HDR_TO_SDR_USING_OPEN_GL else Composition.HDR_MODE_KEEP_HDR)
    if (fades) {
        val shots = items.map { frameUs(it.first.frames) }
        builder.setEffects(Effects(emptyList(), listOf(FadeMatrix(shots))))
    }
    return builder.build()
}

private fun edit(seg: Segment.Plain, uri: String, muted: Boolean): EditedMediaItem {
    val lengthUs = frameUs(seg.frames)
    val media = MediaItem.Builder().setUri(uri)
    if (seg.isVideo) {
        val startUs = Math.round(seg.start * 1_000_000)
        media.setClippingConfiguration(
            MediaItem.ClippingConfiguration.Builder()
                .setStartPositionUs(startUs)
                .setEndPositionUs(startUs + lengthUs)
                .build()
        )
    } else {
        media.setImageDurationMs((lengthUs + 999) / 1000)
    }
    val item = EditedMediaItem.Builder(media.build())
        .setRemoveAudio(muted)
        .setEffects(Effects(emptyList(), listOf(
            Presentation.createForWidthAndHeight(WIDTH, HEIGHT, Presentation.LAYOUT_SCALE_TO_FIT_WITH_CROP),
            FrameDropEffect.createDefaultFrameDropEffect(FPS.toFloat()),
        )))
    if (!seg.isVideo) item.setDurationUs(lengthUs).setFrameRate(FPS)
    return item.build()
}

/** Scales RGB by the fade-through-black curve of whichever shot is on screen. */
private class FadeMatrix(private val shotsUs: List<Long>) : RgbMatrix {
    override fun getMatrix(presentationTimeUs: Long, useHdr: Boolean): FloatArray {
        val b = Fade.timeline(presentationTimeUs, shotsUs)
        return floatArrayOf(
            b, 0f, 0f, 0f,
            0f, b, 0f, 0f,
            0f, 0f, b, 0f,
            0f, 0f, 0f, 1f,
        )
    }
}

fun transformer(context: Context, listener: Transformer.Listener): Transformer =
    Transformer.Builder(context)
        .setVideoMimeType(MimeTypes.VIDEO_H264)
        .setAudioMimeType(MimeTypes.AUDIO_AAC)
        .addListener(listener)
        .build()
