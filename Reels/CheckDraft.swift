import Foundation

@main
enum CheckDraft {
    static func main() throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at:dir) }
        let store = DraftStore(directory:dir)
        var project = ReelDraft(name:"Demo")
        project.marks = [Mark(id:"still",keep:true,start:0,seconds:2),
                         Mark(id:"hidden",keep:false,start:1,seconds:45),
                         Mark(id:"movie",keep:true,start:8,seconds:7)]
        project.fades = true
        try store.save(project)
        let loaded = try store.read()
        precondition(loaded.drafts == [project])
        let seq = loaded.drafts[0].timeline
        precondition(seq.count == 2 && seq[1].offset == 2 && seq[1].end == 9)
        precondition(seq[1].sourceTime(3.5) == 9.5 && seq[1].sourceTime(10) == 15)
        var history = RevisionStack()
        history.record(project)
        project.marks.reverse()
        let saved = project
        project = history.undo(project)!
        precondition(project.marks.first?.id == "still")
        precondition(history.redo(project) == saved)
        var copy = project.duplicate()
        copy.marks[0].seconds = 4
        try store.save(copy)
        try Data("bad".utf8).write(to:dir.appendingPathComponent("old.json"))
        let reopened = try store.read()
        precondition(reopened.unreadable == 1 && reopened.drafts.count == 2)
        precondition(reopened.drafts.contains(project) && reopened.drafts.contains(copy))
        print("Independent copies, restore, undo, redo, skipped shot, timing and corruption checks passed")
    }
}
