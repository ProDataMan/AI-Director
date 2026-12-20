import PhotosUI
import SwiftUI
import Photos
import Vision
import AVKit

struct Shot: Identifiable {
    let asset: PHAsset?
    var fixtureID = ""
    let thumbnail: UIImage
    let score: Float
    let sourceLength: Double
    var labels: [String] = []
    var signature: [UInt8] = []
    var change = 0.0
    var keep = false
    var start = 0.0
    var seconds = 2.0
    var id: String { asset?.localIdentifier ?? fixtureID }
    var video: Bool { asset?.mediaType == .video }
}

enum LocalMedia {
    static func video(_ input: PHAsset?) async -> AVAsset? {
        guard let asset = input else { return nil }
        let options = PHVideoRequestOptions()
        options.version = .original
        options.isNetworkAccessAllowed = false
        options.deliveryMode = .highQualityFormat
        return await withCheckedContinuation { continuation in
            PHImageManager.default().requestAVAsset(forVideo: asset, options: options) { value, _, _ in
                continuation.resume(returning: value)
            }
        }
    }

    static func photo(_ asset: PHAsset, full: Bool = false) async -> UIImage? {
        let options = PHImageRequestOptions()
        options.isNetworkAccessAllowed = false
        options.deliveryMode = .highQualityFormat
        let size = full ? PHImageManagerMaximumSize : CGSize(width: 512, height: 512)
        return await withCheckedContinuation { continuation in
            PHImageManager.default().requestImage(for: asset, targetSize: size, contentMode: .aspectFit,
                                                  options: options) { value, _ in
                continuation.resume(returning: value)
            }
        }
    }

    static func fingerprint(_ image: CGImage) -> [UInt8] {
        var pixels = [UInt8](repeating:0,count:16*16*4)
        let success = pixels.withUnsafeMutableBytes { buffer -> Bool in
            guard let context = CGContext(data:buffer.baseAddress,width:16,height:16,bitsPerComponent:8,
                bytesPerRow:64,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue)
            else { return false }
            context.interpolationQuality = .medium
            context.draw(image,in:CGRect(x:0,y:0,width:16,height:16))
            return true
        }
        return success ? pixels : []
    }

    static func rank(_ asset: PHAsset, brief: Brief) async -> Shot? {
        var frames: [(UIImage, Double)] = []
        var length = 0.0
        if asset.mediaType == .video {
            guard let source = await video(asset),
                  let duration = try? await source.load(.duration),
                  duration.seconds.isFinite, duration.seconds >= 0.2 else { return nil }
            length = duration.seconds
            let generator = AVAssetImageGenerator(asset: source)
            generator.appliesPreferredTrackTransform = true
            generator.maximumSize = CGSize(width:512,height:512)
            for fraction in length > 3 ? [0.0,0.5,1.0] : [0.0] {
                let start = max(0,length-2)*fraction
                let time = CMTime(seconds:start+min(1,length/2), preferredTimescale:600)
                if let result = try? await generator.image(at: time) {
                    frames.append((UIImage(cgImage:result.image),start))
                }
            }
        } else if let image = await photo(asset) {
            frames.append((image,0))
        }
        var prior: [UInt8] = []
        var change = 0.0
        var highest = -Double.infinity
        var best: Shot?
        for (image,start) in frames {
            guard let cg = image.cgImage else { continue }
            let request = VNCalculateImageAestheticsScoresRequest()
            let classifier = VNClassifyImageRequest()
            let handler = VNImageRequestHandler(cgImage:cg,options:[:])
            try? handler.perform([request])
            try? handler.perform([classifier])
            let tags = (classifier.results ?? []).filter { $0.confidence >= 0.2 }.prefix(8).map { $0.identifier }
            let pixels = fingerprint(cg)
            if !pixels.isEmpty && prior.count == pixels.count {
                let distance = zip(prior,pixels).reduce(0) { $0 + abs(Int($1.0)-Int($1.1)) }
                change = max(change, min(1, Double(distance)/Double(pixels.count)/80))
            }
            prior = pixels
            let result = request.results?.first
            let value = (result?.overallScore ?? 0) + (asset.isFavorite ? 0.25 : 0)
                - (result?.isUtility == true ? 1 : 0)
            let rank = Double(value) + brief.relevance(tags)
            guard rank > highest else { continue }
            highest = rank
            best = Shot(asset:asset, thumbnail:image, score:value, sourceLength:length, labels:tags, signature:pixels, start:start,
                        seconds:asset.mediaType == .video ? min(2,length) : 2)
        }
        best?.change = change
        return best
    }

    static func candidates(from: Date, through: Date) -> [PHAsset] {
        let options = PHFetchOptions()
        let calendar = Calendar.current
        let end = calendar.date(byAdding:.day,value:1,to:calendar.startOfDay(for:through))!
        options.predicate = NSPredicate(format:"creationDate >= %@ AND creationDate < %@ AND (mediaType == 1 OR mediaType == 2)",
                                        calendar.startOfDay(for:from) as NSDate,end as NSDate)
        options.sortDescriptors = [NSSortDescriptor(key:"creationDate",ascending:false)]
        options.fetchLimit = 100
        let result = PHAsset.fetchAssets(with: options)
        return result.objects(at:IndexSet(integersIn:0..<result.count)).filter {
            #if compiler(>=6.2)
            if #available(iOS 26, *), $0.mediaSubtypes.contains(.videoScreenRecording) { return false }
            #endif
            return !$0.mediaSubtypes.contains(.photoScreenshot)
        }
    }
}

struct ReelPicker: View {
    @State private var draft: ReelDraft
    @State private var history = RevisionStack()
    @State private var sources: [String:Shot] = [:]
    @State private var busy = false
    @State private var status = "Choose dates to search up to 100 recent items stored on this iPhone."
    @State private var saveError = ""
    @State private var nearby = false
    @State private var pairingKey = ""
    @State private var package: PackageFile?
    @State private var editing: Shot?
    @State private var preview = false
    @State private var confirm = false
    @State private var showCopy = false
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var phase

    init(project: ReelDraft) { _draft = State(initialValue:project) }

    private var kept: [Shot] { draft.timeline.compactMap { resolve($0.mark) } }
    private var playable: Bool { !kept.isEmpty && kept.count == draft.timeline.count }

    private func resolve(_ mark: Mark) -> Shot? {
        guard var shot = sources[mark.id] else { return nil }
        shot.keep = mark.keep
        shot.start = mark.start
        shot.seconds = mark.seconds
        return shot
    }

    private func persist() {
        do { try DraftStore.local.save(draft); saveError = "" }
        catch { saveError = "Changes unsaved. " + error.localizedDescription }
    }

    private func commit(_ value: ReelDraft, record: Bool = true) {
        guard draft != value else { return }
        if record { history.record(draft) }
        draft = value
        draft.modified = Date()
        persist()
        if !record && draft.marks.contains(where:{sources[$0.id] == nil}) {
            Task { await reload() }
        }
    }

    private func field<T>(_ key: WritableKeyPath<ReelDraft,T>) -> Binding<T> {
        Binding(get:{ draft[keyPath:key] },set:{ newValue in
            var updated = draft
            updated[keyPath:key] = newValue
            commit(updated)
        })
    }

    private func apply(_ shot: Shot) {
        guard let i = draft.marks.firstIndex(where:{$0.id == shot.id}) else { return }
        var updated = draft
        updated.marks[i].start = shot.start
        updated.marks[i].seconds = shot.seconds
        commit(updated)
    }

    var body: some View {
        NavigationStack {
            List {
                Section("Project") {
                    TextField("Project name",text:field(\.name))
                    if !saveError.isEmpty { Text(saveError).foregroundStyle(.red) }
                    HStack {
                        Button("Undo") {
                            if let old = history.undo(draft) { commit(old,record:false) }
                        }.disabled(history.past.isEmpty)
                        Spacer()
                        Button("Redo") {
                            if let next = history.redo(draft) { commit(next,record:false) }
                        }.disabled(history.future.isEmpty)
                    }.buttonStyle(.borderless)
                }
                StyleShelf(reference:field(\.referenceID),brief:field(\.editBrief))
                Section("Find moments") {
                    TextField("Try: 30-second energetic sushi reel",text:Binding(
                        get:{draft.prompt ?? ""},set:{field(\.prompt).wrappedValue = $0}),axis:.vertical)
                    Picker("Profile",selection:Binding(get:{draft.profileChoice ?? .auto},
                        set:{field(\.profileChoice).wrappedValue = $0})) {
                        ForEach(Profile.allCases,id:\.self) { p in Text(p.rawValue).tag(p) }
                    }
                    Toggle("Skip previously posted shots",isOn:Binding(get:{draft.skipPublished ?? true},
                        set:{field(\.skipPublished).wrappedValue = $0}))
                    Text("Topic keywords and 5–90 seconds. Choose dates below. Place names and identities are not verified.").font(.caption)
                    DatePicker("From",selection:field(\.from),displayedComponents:.date)
                    DatePicker("Through",selection:field(\.through),displayedComponents:.date)
                    Button("Suggest a Reel") {
                        if draft.marks.isEmpty { Task { await scan() } } else { confirm = true }
                    }.disabled(Calendar.current.startOfDay(for:draft.from) > draft.through)
                    if busy { ProgressView() }
                    Text(status).font(.footnote)
                    if draft.marks.contains(where:{sources[$0.id] == nil}) {
                        Button("Retry missing items") { Task { await reload() } }
                    }
                }
                if let set = draft.stories { storySection(set) }
                Section("Preview only") {
                    Toggle("Mute original audio",isOn:field(\.muted))
                    Toggle("Fade through black",isOn:field(\.fades))
                    Text("AirDrop sends full original videos including audio, metadata and footage outside your marks. Photos edits are bypassed.").font(.footnote)
                }
                Section("Playback order · tap a thumbnail to edit") {
                    ForEach(draft.marks) { mark in row(mark) }
                        .onMove { offsets,destination in
                            var updated = draft
                            updated.marks.move(fromOffsets:offsets,toOffset:destination)
                            commit(updated)
                        }
                }
            }
            .navigationTitle("Reel director")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement:.topBarLeading) {
                    Button("Projects") { persist(); if saveError.isEmpty { dismiss() } }
                }
                ToolbarItem(placement:.topBarTrailing) { EditButton() }
            }
            .safeAreaInset(edge:.bottom) {
                VStack {
                    Text(String(format:"%d shots · %.1f s",draft.timeline.count,draft.timeline.last?.end ?? 0))
                    HStack {
                        Button("Play Reel") { preview = true }.buttonStyle(.borderedProminent)
                        Menu("Share full sources") {
                            Button("Nearby computer") { nearby = true }
                            Button("AirDrop / Share Sheet") { Task { await prepare() } }
                        }.buttonStyle(.bordered)
                    }.disabled(!playable)
                    if kept.count != draft.timeline.count {
                        Text("Restore or deselect missing items first.").font(.caption)
                    }
                }.frame(maxWidth:.infinity).padding(.vertical,8).background(.regularMaterial)
            }
            .disabled(busy)
            .confirmationDialog("Replace this sequence?",isPresented:$confirm) {
                Button("Rescan and replace edits",role:.destructive) { Task { await scan() } }
            }
            .sheet(item:$editing) { shot in TrimView(shot:shot,apply:apply) }
            .sheet(isPresented:$nearby) { SendView(shots:kept,directions:draft.directions,key:$pairingKey,referenceID:draft.referenceID,editBrief:draft.editBrief) }
            .sheet(item:$package) { file in SharePackage(file:file) }
            .fullScreenCover(isPresented:$preview) { ReelPlayback(project:draft,sources:sources) }
            .task {
                if !draft.marks.isEmpty && sources.isEmpty { await reload() }
                #if targetEnvironment(simulator)
                if ProcessInfo.processInfo.arguments.contains("--test-reel-scan") && draft.marks.isEmpty {
                    await runSmokeTest()
                }
                #endif
            }
            .onChange(of:phase) { _,state in if state != .active { persist() } }
        }
    }

    private func storySection(_ set: StorySet) -> some View {
        Section("Versions · " + set.profile.rawValue) {
            Picker("Version",selection:Binding(get:{set.active},set:{ style in
                var updated = draft
                updated.select(style)
                commit(updated)
            })) {
                ForEach(Style.allCases,id:\.self) { style in Text(style.rawValue).tag(style) }
            }.pickerStyle(.segmented)
            Text(set.reasons[set.active.rawValue] ?? "").font(.caption)
            Text("Target " + String(Int(set.target)) + " s. Suggestions under each shot are notes for Resolve.").font(.caption)
            DisclosureGroup("Caption and publishing",isExpanded:$showCopy) {
                Text(draft.caption).textSelection(.enabled)
                Button("Copy caption and hashtags") { UIPasteboard.general.string = draft.caption }
                Toggle("Plan a date locally",isOn:Binding(get:{draft.scheduled != nil},set:{ enabled in
                    field(\.scheduled).wrappedValue = enabled ? Date() : nil
                }))
                if let date = draft.scheduled {
                    DatePicker("Planned",selection:Binding(get:{date},set:{field(\.scheduled).wrappedValue = $0}))
                }
                Button(draft.published == nil ? "Mark this selection as posted" : "Clear posted record") {
                    field(\.published).wrappedValue = draft.published == nil ? draft.timeline.map(\.id) : nil
                }.disabled(draft.published == nil && draft.timeline.isEmpty)
                Text("Local history only. Nothing is posted or scheduled on Instagram.").font(.caption)
            }
            if !(draft.feedback ?? [:]).isEmpty {
                Button("Reset this project’s label preferences") { field(\.feedback).wrappedValue = nil }
            }
        }
    }

    #if targetEnvironment(simulator)
    @MainActor private func runSmokeTest() async {
        let progress = URL.documentsDirectory.appendingPathComponent("progress.txt")
        try? FileManager.default.createDirectory(at:URL.documentsDirectory,withIntermediateDirectories:true)
        try? "Started simulator editor".write(to:progress,atomically:true,encoding:.utf8)
        var samples: [Shot] = []
        for (i,color) in [UIColor.red,UIColor.blue,UIColor.green].enumerated() {
            let image = UIGraphicsImageRenderer(size:CGSize(width:90,height:160)).image { ctx in
                color.setFill()
                ctx.fill(CGRect(x:0,y:0,width:90,height:160))
            }
            if let cg = image.cgImage {
                samples.append(Shot(asset:nil,fixtureID:"demo-\(i)",thumbnail:image,score:0,
                                    sourceLength:0,labels:["travel"],signature:LocalMedia.fingerprint(cg)))
            }
        }
        finishScan(samples,brief:Brief("cinematic travel",choice:.auto),available:3)
        try? "Plan returned".write(to:progress,atomically:true,encoding:.utf8)
        var report = "FAIL " + status
        if playable && sources.count >= 3 && draft.stories?.others.count == 2 {
            var copy = draft
            copy.select(.energy)
            commit(copy)
            if let restored = try? DraftStore.local.read().drafts.first(where: { $0.id == draft.id }),
               restored.stories?.active == .energy, restored.timeline.count == draft.timeline.count {
                preview = true
                try? await Task.sleep(for:.seconds(2))
                report = "PASS simulator planned synthetic stills, saved three options, restored selected option and requested preview"
            }
        }
        let path = URL.documentsDirectory.appendingPathComponent("scan-check.txt")
        try? report.write(to:path,atomically:true,encoding:.utf8)
    }
    #endif

    private func row(_ mark: Mark) -> some View {
        HStack {
            if let shot = resolve(mark) {
                Button { editing = shot } label: {
                    Image(uiImage:shot.thumbnail).resizable().scaledToFill()
                        .frame(width:62,height:84).clipped().cornerRadius(7)
                }.buttonStyle(.borderless).accessibilityLabel("Edit shot")
                VStack(alignment:.leading) {
                    Text(shot.video ? "Video" : "Photo").bold()
                    if let set = draft.stories {
                        Text((set.tags[mark.id] ?? []).prefix(2).joined(separator:" · ")).font(.caption2)
                        if mark.keep {
                            Menu(draft.suggestion(mark.id)) {
                                ForEach(["Automatic"] + Planner.effects,id:\.self) { cue in
                                    Button(cue) {
                                        var updated = draft
                                        updated.stories?.cues[draft.cueKey(mark.id)] = cue == "Automatic" ? nil : cue
                                        commit(updated)
                                    }
                                }
                            }.font(.caption)
                        }
                    }
                    Text(String(format:"%.2f s",shot.seconds))
                    if shot.video { Text(String(format:"From %.2f s",shot.start)).font(.caption) }
                }
            } else { Text("Unavailable · \(mark.seconds, specifier: "%.2f") s") }
            Spacer()
            Toggle("Keep",isOn:Binding(get:{ mark.keep },set:{ value in
                guard let i = draft.marks.firstIndex(where:{$0.id == mark.id}) else { return }
                var updated = draft
                updated.marks[i].keep = value
                var weights = draft.feedback ?? [:]
                for label in draft.stories?.tags[mark.id] ?? [] {
                    weights[label] = min(0.2,max(-0.2,(weights[label] ?? 0) + (value ? 0.05 : -0.05)))
                }
                updated.feedback = weights
                commit(updated)
            })).labelsHidden().disabled(!mark.keep && draft.timeline.count >= 25)
        }
    }

    @MainActor private func reload() async {
        busy = true
        defer { busy = false }
        let assets = PHAsset.fetchAssets(withLocalIdentifiers:draft.marks.map(\.id),options:nil)
        var loaded: [String:Shot] = [:]
        for i in 0..<assets.count {
            status = "Restoring \(i+1) of \(assets.count)"
            let asset = assets.object(at:i)
            guard let mark = draft.marks.first(where:{$0.id == asset.localIdentifier}),
                  let image = await LocalMedia.photo(asset) else { continue }
            var length = 0.0
            if asset.mediaType == .video {
                guard let source = await LocalMedia.video(asset),
                      let duration = try? await source.load(.duration),
                      duration.seconds + 0.001 >= mark.start + mark.seconds else { continue }
                length = duration.seconds
            }
            loaded[mark.id] = Shot(asset:asset,thumbnail:image,score:0,sourceLength:length)
        }
        sources = loaded
        status = "Restored \(loaded.count) of \(draft.marks.count). Changes save on this iPhone."
    }
    @MainActor private func scan() async {
        busy = true
        defer { busy = false }
        let auth = await PHPhotoLibrary.requestAuthorization(for:.readWrite)
        guard auth == .authorized || auth == .limited else {
            status = "Allow Photos access in Settings to find moments."
            return
        }
        let saved = StyleShelf.names()
        let assets = LocalMedia.candidates(from:draft.from,through:draft.through).filter {
            $0.localIdentifier != draft.referenceID && saved[$0.localIdentifier] == nil
        }
        let brief = Brief(draft.prompt ?? "",choice:draft.profileChoice ?? .auto)
        var ranked: [Shot] = []
        for (index,asset) in assets.enumerated() {
            status = "Reviewing \(index+1) of \(assets.count)"
            if let shot = await LocalMedia.rank(asset,brief:brief) { ranked.append(shot) }
        }
        finishScan(ranked,brief:brief,available:assets.count)
    }

    @MainActor private func finishScan(_ ranked:[Shot],brief:Brief,available:Int) {
        guard !ranked.isEmpty else {
            status = "No readable local matches. Your previous sequence is unchanged."
            return
        }
        let input = ranked.map { shot in
            Moment(id:shot.id,date:shot.asset?.creationDate ?? .distantPast,quality:Double(shot.score),
                   start:shot.start,length:shot.sourceLength,labels:shot.labels,
                   signature:shot.signature,change:shot.change)
        }
        var posted = Set<String>()
        if draft.skipPublished ?? true {
            do {
                for project in try DraftStore.local.read().drafts {
                    posted.formUnion(project.published ?? [])
                }
            } catch { status = "Could not read post history. Try again."; return }
        }
        let (set,marks) = Planner.generate(input,brief:brief,weights:draft.feedback ?? [:],used:posted)
        sources = Dictionary(uniqueKeysWithValues:ranked.map { ($0.id,$0) })
        var updated = draft
        updated.stories = set
        updated.marks = marks
        commit(updated)
        let matches = input.filter { brief.relevance($0.labels) > 0 }.count
        status = "\(ranked.count) reviewed · \(matches) topic matches · \(available-ranked.count) unavailable. Unchecked alternatives stay available."
    }

    @MainActor private func prepare() async {
        busy = true
        defer { busy = false }
        status = "Copying full sources and recording your edit points…"
        do {
            package = try await Transfer.make(kept,directions:draft.directions,referenceID:draft.referenceID,editBrief:draft.editBrief)
            status = "Choose AirDrop and your nearby Mac in the share sheet."
        } catch { status = "Export stopped. Check local availability and free space. " + error.localizedDescription }
    }
}

struct TrimView: View {
    @State var shot: Shot
    let apply: (Shot) -> Void
    @Environment(\.dismiss) private var dismiss
    @State private var player: AVPlayer?
    var body: some View {
        NavigationStack {
            Form {
                if shot.video {
                    if let player {
                        VideoPlayer(player:player).frame(height:260)
                        Button("Play selection") { seek(); player.play() }
                    } else { Text("Opening local video…") }
                    Text(String(format:"In %.2f s   •   Out %.2f s",shot.start,shot.start + shot.seconds))
                    Text(String(format:"Available before %.2f s   •   After %.2f s",shot.start,max(0,shot.sourceLength-shot.start-shot.seconds))).font(.caption)
                    Slider(value:$shot.start,in:0...max(0.01,shot.sourceLength-0.101))
                        .onChange(of:shot.start) { _, _ in
                            shot.seconds = min(shot.seconds,shot.sourceLength-shot.start)
                            seek()
                        }
                } else {
                    Image(uiImage:shot.thumbnail).resizable().scaledToFit().frame(maxHeight:300)
                }
                Text(String(format:"Duration %.2f s",shot.seconds))
                Slider(value:$shot.seconds,in:0.1...max(0.101,shot.video ? min(60,shot.sourceLength-shot.start) : 10))
                    .onChange(of:shot.seconds) { _, _ in seek() }
            }
            .toolbar { Button("Done") { apply(shot); dismiss() } }
            .task {
                if shot.video, let asset = await LocalMedia.video(shot.asset) {
                    player = AVPlayer(playerItem:AVPlayerItem(asset:asset))
                    seek()
                }
            }
            .onDisappear { player?.pause() }
        }
    }
    private func seek() {
        player?.pause()
        player?.currentItem?.forwardPlaybackEndTime = CMTime(seconds:shot.start+shot.seconds,preferredTimescale:600)
        player?.seek(to:CMTime(seconds:shot.start,preferredTimescale:600),toleranceBefore:.zero,toleranceAfter:.zero)
    }
}

private struct StyleShelf: View {
    @Binding var reference:String?
    @Binding var brief:String?
    @State private var selection:PhotosPickerItem?
    @State private var label = ""
    @State private var notice = ""
    @State private var library = StyleShelf.names()
    static func names() -> [String:String] {
        UserDefaults.standard.dictionary(forKey:"studio.referenceNames") as? [String:String] ?? [:]
    }
    private func save() {
        UserDefaults.standard.set(library,forKey:"studio.referenceNames")
    }
    var body:some View {
        Section("Creative direction") {
            TextField("Slow motion intro, title Seattle, end with @handle",text:Binding(
                get:{brief ?? ""},set:{brief = String($0.prefix(500))}),axis:.vertical)
            DisclosureGroup("Reference library") {
                TextField("Name this style",text:$label)
                PhotosPicker("Choose video from Photos",selection:$selection,matching:.videos,photoLibrary:.shared())
                    .onChange(of:selection) { _,item in
                        guard let item else { return }
                        selection = nil
                        Task { await attach(item) }
                    }
                ForEach(library.keys.sorted(),id:\.self) { id in
                    HStack {
                        Button {
                            reference = id
                        } label: {
                            Label(library[id] ?? "Style",systemImage:reference == id ? "checkmark.circle.fill" : "film")
                        }
                        Spacer()
                        Button("Forget",role:.destructive) {
                            if reference == id { reference = nil }
                            library.removeValue(forKey:id)
                            save()
                        }
                    }.buttonStyle(.borderless)
                }
                if !notice.isEmpty { Text(notice).font(.caption) }
            }
            if let id = reference {
                Text("Attached · " + (library[id] ?? "Saved project reference"))
                Text("Sharing sends this entire original recording, including sound and metadata, separately from your shots. Keep it on this phone and outside the sequence.").font(.caption)
                Button("Detach reference") { reference = nil }
            }
            Text("Use Style an alternate cut on the desktop to apply these choices.").font(.caption)
        }
    }
    @MainActor private func attach(_ item:PhotosPickerItem) async {
        let auth = await PHPhotoLibrary.requestAuthorization(for:.readWrite)
        guard auth == .authorized || auth == .limited, let id = item.itemIdentifier,
              let asset = PHAsset.fetchAssets(withLocalIdentifiers:[id],options:nil).firstObject,
              asset.mediaType == .video else {
            notice = "Allow Photos access to this recording and select it again."
            return
        }
        let name = label.trimmingCharacters(in:.whitespacesAndNewlines)
        library[id] = name.isEmpty ? "Style \(library.count+1)" : String(name.prefix(60))
        save()
        reference = id
        label = ""
        notice = ""
    }
}
