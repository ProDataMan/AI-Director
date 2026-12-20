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
        project.referenceID = "test-recording"
        project.editBrief = "Slow motion opening"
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
        let brief = Brief("Make a 15-second cinematic sushi Reel",choice:.auto)
        precondition(brief.target == 15 && brief.profile == .food)
        var assets: [Moment] = []
        for i in 0..<18 {
            let pixel = UInt8(i == 3 ? 20 : i*10)
            let date = Date(timeIntervalSince1970:Double(i))
            let labels: [String] = i == 2 ? ["sushi"] : ["train"]
            let candidate = Moment(id:String(i),date:date,quality:0,start:2,length:6,
                                   labels:labels,signature:[pixel],change:Double(i)/100)
            assets.append(candidate)
        }
        let (stories,marks) = Planner.generate(assets,brief:brief,used:["1"])
        precondition(stories.active == .cinema && marks[0].id == "2")
        precondition(!marks.contains { $0.keep && ["1","3"].contains($0.id) })
        var test = ReelDraft(name:"Three cuts")
        test.marks = marks
        test.stories = stories
        precondition(test.timeline.last?.end == 15)
        test.marks[0].seconds = 1.75
        test.select(.energy)
        precondition(test.marks[0].seconds == 1.25)
        test.select(.story)
        precondition(test.timeline.first?.id == "0")
        test.select(.cinema)
        precondition(test.marks[0].seconds == 1.75)
        precondition(test.directions.first?.suggestion == "Slow detail")
        let encoded = try JSONEncoder().encode(test.directions)
        precondition(!String(decoding:encoded,as:UTF8.self).contains("id"))
        try store.save(test)
        let restored = try store.read()
        precondition(restored.drafts.contains(test))
        print("Independent copies, restore, undo, redo, skipped shot, timing and corruption checks passed")
    }
}
