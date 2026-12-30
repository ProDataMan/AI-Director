package io.github.prodataman.aidirector.core.draft

import java.io.File
import kotlinx.serialization.json.Json

/** Drafts as JSON files in app-private storage; writes go through a temp file and rename. */
class DraftStore(private val dir: File) {
    private val json = Json { ignoreUnknownKeys = true }

    /** Files skipped by the last [list] because they could not be read. */
    var unreadable = 0
        private set

    fun save(d: Draft) {
        dir.mkdirs()
        val tmp = File(dir, "${d.id}.json.tmp")
        tmp.writeText(json.encodeToString(Draft.serializer(), d))
        if (!tmp.renameTo(File(dir, "${d.id}.json"))) {
            tmp.delete()
            throw java.io.IOException("Could not save the project")
        }
    }

    fun list(): List<Draft> {
        var bad = 0
        val drafts = dir.listFiles { f -> f.isFile && f.name.endsWith(".json") }.orEmpty().mapNotNull { f ->
            runCatching { json.decodeFromString(Draft.serializer(), f.readText()) }.getOrElse { bad++; null }
        }
        unreadable = bad
        return drafts.sortedByDescending { it.modified }
    }

    fun delete(id: String) {
        File(dir, "$id.json").delete()
    }
}
