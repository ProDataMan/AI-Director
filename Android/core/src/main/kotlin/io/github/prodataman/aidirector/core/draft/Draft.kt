package io.github.prodataman.aidirector.core.draft

import io.github.prodataman.aidirector.core.render.EFFECTS
import kotlinx.serialization.Serializable

const val PHOTO_DEFAULT = 2.0
const val PHOTO_MIN = 0.5
const val PHOTO_MAX = 10.0
const val VIDEO_DEFAULT = 3.0
const val VIDEO_MIN = 0.1

/** One shot: a gallery content URI with a non-destructive in point and length (out = start + seconds). */
@Serializable
data class Mark(
    val uri: String,
    val isVideo: Boolean,
    val duration: Double,
    val keep: Boolean = true,
    val start: Double = 0.0,
    val seconds: Double,
    /** On-phone render effect only; the computer always gets a plain cut. */
    val effect: String = "cut",
) {
    companion object {
        fun create(uri: String, isVideo: Boolean, duration: Double) =
            Mark(uri, isVideo, duration, seconds = if (isVideo) minOf(duration, VIDEO_DEFAULT).coerceAtLeast(VIDEO_MIN) else PHOTO_DEFAULT)
    }
}

@Serializable
data class Draft(
    val id: String,
    val name: String,
    val marks: List<Mark>,
    val brief: String? = null,
    val modified: Long,
    val muted: Boolean = false,
    val fades: Boolean = false,
)

/** Edits a draft with undo/redo; every edit records the previous state and clears redo. */
class DraftEditor(initial: Draft) {
    var draft: Draft = initial
        private set
    private val undoStack = ArrayDeque<Draft>()
    private val redoStack = ArrayDeque<Draft>()

    private fun commit(next: Draft) {
        if (next == draft) return
        undoStack.addLast(draft)
        redoStack.clear()
        draft = next
    }

    private fun replace(i: Int, mark: Mark) = commit(draft.copy(marks = draft.marks.toMutableList().also { it[i] = mark }))

    fun move(from: Int, to: Int) =
        commit(draft.copy(marks = draft.marks.toMutableList().also { it.add(to, it.removeAt(from)) }))

    fun setKeep(i: Int, keep: Boolean) = replace(i, draft.marks[i].copy(keep = keep))

    fun rename(name: String) = commit(draft.copy(name = name))

    fun setEffect(i: Int, effect: String) {
        require(effect in EFFECTS) { "Unknown effect $effect" }
        replace(i, draft.marks[i].copy(effect = effect))
    }

    fun setMuted(muted: Boolean) = commit(draft.copy(muted = muted))

    fun setFades(fades: Boolean) = commit(draft.copy(fades = fades))

    fun setBrief(text: String) = commit(draft.copy(brief = text.ifBlank { null }))

    fun trim(i: Int, start: Double, seconds: Double) {
        val m = draft.marks[i]
        replace(i, if (m.isVideo) {
            val s = start.coerceIn(0.0, maxOf(0.0, m.duration - VIDEO_MIN))
            m.copy(start = s, seconds = seconds.coerceIn(VIDEO_MIN, maxOf(VIDEO_MIN, m.duration - s)))
        } else {
            m.copy(start = 0.0, seconds = seconds.coerceIn(PHOTO_MIN, PHOTO_MAX))
        })
    }

    fun undo(): Boolean {
        val prev = undoStack.removeLastOrNull() ?: return false
        redoStack.addLast(draft); draft = prev; return true
    }

    fun redo(): Boolean {
        val next = redoStack.removeLastOrNull() ?: return false
        undoStack.addLast(draft); draft = next; return true
    }

    fun kept(): List<Mark> = draft.marks.filter { it.keep }
}
