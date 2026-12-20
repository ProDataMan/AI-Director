import Foundation

enum Style: String, CaseIterable, Codable {
    case cinema = "Cinematic"
    case energy = "High energy"
    case story = "Story"
}

enum Profile: String, CaseIterable, Codable {
    case auto = "Automatic", travel = "Travel", food = "Food", road = "Road trip"
    case snow = "Snow sports", night = "Nightlife", pets = "Pets", promo = "Restaurant promo"

    var words: [String] {
        switch self {
        case .auto: return []
        case .travel: return ["travel","landscape","mountain","beach","building","architecture","train","temple","city","skyline","ocean","sunset"]
        case .food: return ["sushi","restaurant","food","dish","meal","pizza","drink","dessert","cuisine","noodle","coffee","burger","soup","cake","bread","seafood"]
        case .road: return ["tesla","road","car","automobile","vehicle","highway","driving"]
        case .snow: return ["ski","snowboard","snow","skiing","snowboarding"]
        case .night: return ["night","nightlife","neon","bar","concert","stage","festival","music"]
        case .pets: return ["dog","puppy","cat","pet","canine","collie"]
        case .promo: return ["promo","promotion","menu","ohana"]
        }
    }
    var focus: Profile { self == .promo ? .food : self }
    var tag: String { "#" + rawValue.capitalized.replacingOccurrences(of:" ",with:"") }
    var suggestion: String {
        switch self {
        case .food: return "Slow detail"
        case .night: return "Neon title"
        case .snow: return "Speed ramp"
        case .road: return "Map overlay"
        case .pets: return "Freeze frame"
        case .promo: return "Menu title"
        default: return "Location title"
        }
    }
}

struct Brief {
    let tokens: Set<String>
    let topics: [Profile]
    let profile: Profile
    let target: Double
    let style: Style?
    static func words(_ text: String) -> Set<String> {
        let raw = text.lowercased().split { !$0.isLetter && !$0.isNumber }.map(String.init)
        return Set(raw + raw.filter { $0.count > 3 && $0.hasSuffix("s") }.map { String($0.dropLast()) })
    }
    init(_ text: String, choice: Profile) {
        let keys = Self.words(text)
        tokens = keys
        topics = Profile.allCases.filter { !$0.words.allSatisfy { !keys.contains($0) } }
        profile = choice == .auto ? (topics.first ?? .auto) : choice
        style = keys.contains("cinematic") ? .cinema :
            (!keys.isDisjoint(with:["fast","energy","energetic"]) ? .energy : (keys.contains("chronological") ? .story : nil))
        let pattern = #"\b([0-9]{1,3})[ -]*(?:seconds?|secs?|s)\b"#
        if let range = text.lowercased().range(of:pattern,options:.regularExpression),
           let number = Double(text.lowercased()[range].prefix(while: { $0.isNumber })) {
            target = max(5,min(90,number))
        } else { target = 30 }
    }
    func relevance(_ tags: [String]) -> Double {
        let labels = Self.words(tags.joined(separator:" "))
        let exact = labels.intersection(tokens).filter { $0.count > 2 }.count
        let requested = Set((topics + [profile]).map { $0.focus })
        let matches = requested.filter { !labels.isDisjoint(with:$0.words) }.count
        return Double(min(exact,3))*0.7 + Double(matches)*0.8
    }
}

struct Moment {
    let id: String
    let date: Date
    let quality: Double
    let start: Double
    let length: Double
    let labels: [String]
    let signature: [UInt8]
    let change: Double
    func similar(to other: Self) -> Bool {
        guard !signature.isEmpty, signature.count == other.signature.count else { return false }
        let delta = zip(signature,other.signature).reduce(0) { $0 + abs(Int($1.0)-Int($1.1)) }
        return delta < 6 * signature.count
    }
}

struct StorySet: Codable, Equatable {
    var active: Style
    var others: [String:[Mark]]
    var profile: Profile
    var target: Double
    var tags: [String:[String]]
    var reasons: [String:String]
    var cues: [String:String] = [:]
}

struct Planner {
    static let effects = ["Cut","Dissolve","Pixel dissolve","Three panels","Whip pan","Slow detail",
                          "Neon title","Speed ramp","Map overlay","Freeze frame","Menu title","Location title"]
    static func generate(_ input:[Moment], brief: Brief, weights:[String:Double] = [:],
                         used:Set<String> = []) -> (StorySet,[Mark]) {
        let tags = Dictionary(uniqueKeysWithValues:input.map { ($0.id,$0.labels) })
        var profile = brief.profile
        if profile == .auto {
            let counts = Profile.allCases.filter { $0 != .auto && $0 != .promo }.map { p in
                (p,input.filter { !Brief.words($0.labels.joined(separator:" ")).isDisjoint(with:p.words) }.count)
            }
            profile = counts.max { $0.1 < $1.1 }.flatMap { $0.1 > 0 ? $0.0 : nil } ?? .travel
        }
        let defaultStyle: Style = [.road,.snow,.night,.pets].contains(profile) ? .energy :
            ([.food,.promo].contains(profile) ? .story : .cinema)
        let active = brief.style ?? defaultStyle
        var versions: [String:[Mark]] = [:]
        var reasons: [String:String] = [:]
        for style in Style.allCases {
            func value(_ m:Moment) -> Double {
                let preference = m.labels.reduce(0.0) { $0 + (weights[$1] ?? 0) }
                let rhythm = style == .energy ? m.change + (m.length > 0 ? 0.25 : 0) :
                    (style == .cinema ? -m.change*0.5 : 0)
                return m.quality + brief.relevance(m.labels) + rhythm + max(-0.4,min(0.4,preference))
            }
            var scores: [(moment:Moment,score:Double)] = []
            for item in input { scores.append((item,value(item))) }
            scores.sort { lhs,rhs in
                if lhs.score == rhs.score { return lhs.moment.id < rhs.moment.id }
                return lhs.score > rhs.score
            }
            let ranked: [Moment] = scores.map { $0.moment }
            var unique: [Moment] = []
            for item in ranked where !used.contains(item.id) {
                if !unique.contains(where:{ item.similar(to:$0) }) { unique.append(item) }
            }
            let pace = style == .energy ? 1.25 : (style == .cinema ? 3.0 : 2.0)
            let step = max(pace,brief.target/25)
            var remaining = brief.target
            var picked: [Moment] = []
            var durations: [String:Double] = [:]
            for m in unique where picked.count < 25 && remaining >= 0.1 {
                let duration = min(remaining,step,m.length > 0 ? m.length : 10)
                guard duration >= 0.1 else { continue }
                durations[m.id] = duration
                picked.append(m)
                remaining -= duration
            }
            if style == .story { picked.sort { $0.date < $1.date } }
            if style == .cinema && picked.count > 2 {
                picked = [picked[0]] + picked.dropFirst().sorted { $0.date < $1.date }
            }
            let order = picked + ranked.filter { durations[$0.id] == nil }
            versions[style.rawValue] = order.map { m in
                let length = durations[m.id] ?? min(2,m.length > 0 ? m.length : 2)
                return Mark(id:m.id,keep:durations[m.id] != nil,
                            start:max(0,min(m.start,m.length-length)),seconds:length)
            }
            let reason = style == .cinema ? "Detailed opener, longer holds" :
                (style == .energy ? "More frame changes, faster cuts" : "Capture order, steady pace")
            reasons[style.rawValue] = reason + " · " + String(picked.count) + " suggested"
        }
        let selected = versions.removeValue(forKey:active.rawValue) ?? []
        return (StorySet(active:active,others:versions,profile:profile,target:brief.target,tags:tags,reasons:reasons),selected)
    }
}

struct Cue: Codable {
    var shot: Int
    var offset: Double
    var seconds: Double
    var suggestion: String
}

extension ReelDraft {
    mutating func select(_ style:Style) {
        guard var set = stories, set.active != style,
              let next = set.others.removeValue(forKey:style.rawValue) else { return }
        set.others[set.active.rawValue] = marks
        marks = next
        set.active = style
        stories = set
    }
    func cueKey(_ id:String) -> String { (stories?.active.rawValue ?? "") + ":" + id }
    func suggestion(_ id:String) -> String {
        guard let set = stories else { return "Cut" }
        if let override = set.cues[cueKey(id)] { return override }
        guard let index = timeline.firstIndex(where:{$0.id == id}) else { return "Cut" }
        if index == 0 { return set.profile.suggestion }
        let mark = timeline[index].mark
        let previous = timeline[index-1].mark
        if set.active == .energy { return index % 3 == 0 ? "Pixel dissolve" : "Cut" }
        if set.active == .story { return index == 2 ? "Three panels" : "Cut" }
        return previous.seconds > 0.5 && mark.start > 0.25 ? "Dissolve" : "Cut"
    }
    var directions: [Cue] {
        timeline.enumerated().map { i,part in
            Cue(shot:i+1,offset:part.offset,seconds:part.mark.seconds,suggestion:suggestion(part.id))
        }
    }
    var caption: String {
        let p = stories?.profile ?? .travel
        let line: String
        switch p {
        case .food,.promo: line = "Which dish would you try first?"
        case .pets: line = "Who else has a four-legged adventure buddy?"
        case .snow: line = "One more run?"
        case .road: line = "Where should the next stop be?"
        case .night: line = "A few moments from after dark."
        default: line = "Which stop would you add to your list?"
        }
        return name + "\n" + line + "\n" + p.tag + " #Reels"
    }
}
