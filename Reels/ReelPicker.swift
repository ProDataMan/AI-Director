import SwiftUI
import Photos
import Vision
import AVKit

struct Shot: Identifiable {
    let asset: PHAsset
    let thumbnail: UIImage
    let score: Float
    let sourceLength: Double
    var keep = false
    var start = 0.0
    var seconds = 2.0
    var id: String { asset.localIdentifier }
    var video: Bool { asset.mediaType == .video }
}

enum LocalMedia {
    static func video(_ asset: PHAsset) async -> AVAsset? {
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

    static func rank(_ asset: PHAsset) async -> Shot? {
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
        var best: Shot?
        for (image,start) in frames {
            guard let cg = image.cgImage else { continue }
            let request = VNCalculateImageAestheticsScoresRequest()
            try? VNImageRequestHandler(cgImage:cg,options:[:]).perform([request])
            let result = request.results?.first
            let value = (result?.overallScore ?? 0) + (asset.isFavorite ? 0.25 : 0)
                - (result?.isUtility == true ? 1 : 0)
            if let previous = best, previous.score >= value { continue }
            best = Shot(asset:asset, thumbnail:image, score:value, sourceLength:length, start:start,
                        seconds:asset.mediaType == .video ? min(2,length) : 2)
        }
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
            !$0.mediaSubtypes.contains(.photoScreenshot) && !$0.mediaSubtypes.contains(.videoScreenRecording)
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
    @State private var package: PackageFile?
    @State private var editing: Shot?
    @State private var preview = false
    @State private var confirm = false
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
                Section("Find moments") {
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
                        Button("Share full sources") { Task { await prepare() } }.buttonStyle(.bordered)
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
            .sheet(item:$package) { file in SharePackage(file:file) }
            .fullScreenCover(isPresented:$preview) { ReelPlayback(project:draft,sources:sources) }
            .task { if !draft.marks.isEmpty && sources.isEmpty { await reload() } }
            .onChange(of:phase) { _,state in if state != .active { persist() } }
        }
    }

    private func row(_ mark: Mark) -> some View {
        HStack {
            if let shot = resolve(mark) {
                Button { editing = shot } label: {
                    Image(uiImage:shot.thumbnail).resizable().scaledToFill()
                        .frame(width:62,height:84).clipped().cornerRadius(7)
                }.buttonStyle(.borderless).accessibilityLabel("Edit shot")
                VStack(alignment:.leading) {
                    Text(shot.video ? "Video" : "Photo").bold()
                    Text(String(format:"%.2f s",shot.seconds))
                    if shot.video { Text(String(format:"From %.2f s",shot.start)).font(.caption) }
                }
            } else { Text("Unavailable · \(mark.seconds, specifier: "%.2f") s") }
            Spacer()
            Toggle("Keep",isOn:Binding(get:{ mark.keep },set:{ value in
                guard let i = draft.marks.firstIndex(where:{$0.id == mark.id}) else { return }
                var updated = draft
                updated.marks[i].keep = value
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
        let assets = LocalMedia.candidates(from:draft.from,through:draft.through)
        var ranked: [Shot] = []
        for (index,asset) in assets.enumerated() {
            status = "Reviewing \(index+1) of \(assets.count)"
            if let shot = await LocalMedia.rank(asset) { ranked.append(shot) }
        }
        ranked.sort { $0.score > $1.score }
        var selected = Array(ranked.prefix(15))
        if selected.count > 1 {
            let opener = selected.removeFirst()
            selected.sort { ($0.asset.creationDate ?? .distantPast) < ($1.asset.creationDate ?? .distantPast) }
            selected.insert(opener,at:0)
        }
        for i in selected.indices { selected[i].keep = true }
        let shots = selected + ranked.dropFirst(15)
        // Retain just the current scan in memory. Older undo snapshots reload by ID.
        sources = Dictionary(uniqueKeysWithValues: shots.map { ($0.id,$0) })
        var updated = draft
        updated.marks = shots.map { Mark(id:$0.id,keep:$0.keep,start:$0.start,seconds:$0.seconds) }
        commit(updated)
        status = "\(selected.count) suggested. \(assets.count-ranked.count) unavailable. Use Edit to reorder, switches to keep or drop. Up to 25 shots."
    }

    @MainActor private func prepare() async {
        busy = true
        defer { busy = false }
        status = "Copying full sources and recording your edit points…"
        do {
            package = try await Transfer.make(kept)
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
