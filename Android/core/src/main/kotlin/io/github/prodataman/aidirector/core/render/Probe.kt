package io.github.prodataman.aidirector.core.render

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

/** What the renderer needs to know about one source, from `ffprobe -show_streams -show_format -of json`. */
data class SourceInfo(
    val width: Int,
    val height: Int,
    /** Display rotation in degrees: 0, 90, 180 or 270. */
    val rotation: Int,
    val fps: Double,
    val variableRate: Boolean,
    val hdr: Boolean,
    val hasAudio: Boolean,
    val codec: String,
    /** Seconds; 0 when the file doesn't say (a still photo). */
    val duration: Double,
)

object Probe {
    private val HDR_TRANSFERS = setOf("smpte2084", "arib-std-b67")

    fun parse(json: String): SourceInfo {
        val root = Json.parseToJsonElement(json).jsonObject
        val streams = (root["streams"] as? JsonArray).orEmpty().map { it.jsonObject }
        // Like phone_export.probe: the first video stream that isn't cover art.
        val video = streams.firstOrNull { it.text("codec_type") == "video" && !it.attachedPic() }
            ?: throw IllegalArgumentException("No video")
        val rate = video.text("r_frame_rate")
        val avg = video.text("avg_frame_rate")
        val fps = ratio(avg).takeIf { it > 0 } ?: ratio(rate)
        val rotation = video["side_data_list"]?.jsonArray
            ?.firstNotNullOfOrNull { it.jsonObject["rotation"]?.jsonPrimitive?.intOrNull } ?: 0
        val duration = (video.text("duration") ?: (root["format"] as? JsonObject)?.text("duration"))
            ?.toDoubleOrNull() ?: 0.0
        return SourceInfo(
            width = video["width"]?.jsonPrimitive?.intOrNull ?: 0,
            height = video["height"]?.jsonPrimitive?.intOrNull ?: 0,
            rotation = ((rotation % 360) + 360) % 360,
            fps = fps,
            variableRate = rate != null && avg != null && ratio(avg) > 0 && rate != avg,
            hdr = video.text("color_transfer") in HDR_TRANSFERS,
            hasAudio = streams.any { it.text("codec_type") == "audio" },
            codec = video.text("codec_name") ?: "",
            duration = duration,
        )
    }

    private fun JsonObject.text(key: String) = this[key]?.jsonPrimitive?.contentOrNull

    private fun JsonObject.attachedPic() =
        (this["disposition"] as? JsonObject)?.get("attached_pic")?.jsonPrimitive?.intOrNull == 1

    private fun ratio(value: String?): Double {
        val parts = value?.split('/') ?: return 0.0
        val num = parts[0].toDoubleOrNull() ?: return 0.0
        val den = parts.getOrNull(1)?.toDoubleOrNull() ?: 1.0
        return if (den == 0.0) 0.0 else num / den
    }
}
