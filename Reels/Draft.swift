import Foundation

struct Mark: Identifiable, Codable, Equatable {
    let id: String
    var keep: Bool
    var start: Double
    var seconds: Double
}

struct ReelDraft: Codable, Identifiable, Equatable {
    var id = UUID()
    var name: String
    var prompt: String?
    var referenceID: String?
    var editBrief: String?
    var profileChoice: Profile?
    var stories: StorySet?
    var feedback: [String:Double]?
    var published: [String]?
    var scheduled: Date?
    var skipPublished: Bool?
    var from = Calendar.current.date(byAdding: .day, value: -7, to: Date())!
    var through = Date()
    var marks: [Mark] = []
    var muted = false
    var fades = false
    var modified = Date()

    func duplicate() -> Self {
        var copy = self
        copy.id = UUID()
        copy.name += " copy"
        copy.published = nil
        copy.scheduled = nil
        copy.modified = Date()
        return copy
    }

    var timeline: [Segment] {
        var offset = 0.0
        return marks.filter { $0.keep }.map { mark in
            defer { offset += mark.seconds }
            return Segment(mark: mark, offset: offset)
        }
    }
}

struct Segment: Identifiable {
    let mark: Mark
    let offset: Double
    var id: String { mark.id }
    var end: Double { offset + mark.seconds }
    func sourceTime(_ position: Double) -> Double {
        mark.start + max(0, min(position - offset, mark.seconds))
    }
}

struct RevisionStack {
    private(set) var past: [ReelDraft] = []
    private(set) var future: [ReelDraft] = []
    mutating func record(_ old: ReelDraft) {
        past.append(old)
        if past.count > 50 { past.removeFirst() }
        future.removeAll()
    }
    mutating func undo(_ current: ReelDraft) -> ReelDraft? {
        guard let old = past.popLast() else { return nil }
        future.append(current)
        return old
    }
    mutating func redo(_ current: ReelDraft) -> ReelDraft? {
        guard let next = future.popLast() else { return nil }
        past.append(current)
        return next
    }
}

struct DraftStore {
    let directory: URL
    static let local = DraftStore(directory: FileManager.default.urls(for:.applicationSupportDirectory,
        in:.userDomainMask)[0].appendingPathComponent("Reels", isDirectory:true))

    func save(_ draft: ReelDraft) throws {
        var folder = directory
        try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try folder.setResourceValues(values)
        let path = folder.appendingPathComponent(draft.id.uuidString + ".json")
        try JSONEncoder().encode(draft).write(to:path,options:.atomic)
    }

    func read() throws -> (drafts:[ReelDraft], unreadable:Int) {
        guard FileManager.default.fileExists(atPath:directory.path) else { return ([],0) }
        let urls = try FileManager.default.contentsOfDirectory(at:directory,includingPropertiesForKeys:nil)
            .filter { $0.pathExtension == "json" }
        let drafts = urls.compactMap { url -> ReelDraft? in
            guard let d = try? JSONDecoder().decode(ReelDraft.self,from:Data(contentsOf:url)),
                  d.id.uuidString == url.deletingPathExtension().lastPathComponent,
                  Set(d.marks.map(\.id)).count == d.marks.count,
                  d.marks.allSatisfy({ $0.start >= 0 && $0.seconds > 0 && $0.seconds <= 60 }) else { return nil }
            return d
        }
        return (drafts.sorted { $0.modified > $1.modified }, urls.count - drafts.count)
    }
}
