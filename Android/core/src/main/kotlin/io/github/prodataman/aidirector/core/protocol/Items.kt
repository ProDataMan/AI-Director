package io.github.prodataman.aidirector.core.protocol

import kotlinx.serialization.Serializable

private val MEDIA = Regex("""(00[1-9]|01[0-9]|02[0-5])\.(jpg|mov|mp4|m4v)""")
private val DIGEST = Regex("[0-9a-f]{64}")
private val METADATA = setOf("shots.json", "directions.json", "brief.json")
const val MAX_ITEM = 64L * 1024 * 1024 * 1024
const val MAX_MOVIE = 4L * 1024 * 1024 * 1024
val LOOKS = setOf("travel", "adventure", "cinematic", "food")

/** One file of an upload. Properties are declared alphabetically so JSON keys are sorted like Swift's. */
@Serializable
data class Item(val digest: String, val name: String, val size: Long) {
    fun check() {
        val ok = size > 0 && DIGEST.matches(digest) && when {
            name in METADATA -> size <= Frames.MAX_FRAME
            name == "reference.bin" || MEDIA.matches(name) -> size <= MAX_ITEM
            else -> false
        }
        if (!ok) throw ProtocolException("Invalid item $name")
    }
}

/** A finished movie offered by the server. */
@Serializable
data class Movie(val digest: String, val size: Long) {
    fun check() {
        if (size <= 0 || size > MAX_MOVIE || !DIGEST.matches(digest)) throw ProtocolException("Invalid movie")
    }
}

@Serializable
data class Variant(val look: String, val movie: Movie)
