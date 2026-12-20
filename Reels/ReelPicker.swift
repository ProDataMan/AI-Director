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
    @State private var from = Calendar.current.date(byAdding:.day,value:-7,to:Date())!
    @State private var through = Date()
    @State private var shots: [Shot] = []
    @State private var busy = false
    @State private var status = "Choose dates to search up to 100 recent items stored on this iPhone."
    @State private var package: PackageFile?
    @State private var editing: String?
    @State private var confirm = false
    private var kept: [Shot] { shots.filter { $0.keep } }

    var body: some View {
        NavigationStack {
            List {
                Section("Find moments") {
                    DatePicker("From",selection:$from,displayedComponents:.date)
                    DatePicker("Through",selection:$through,displayedComponents:.date)
                    Button("Suggest a Reel") {
                        if shots.isEmpty { Task { await scan() } } else { confirm = true }
                    }.disabled(Calendar.current.startOfDay(for:from) > through)
                    if busy { ProgressView() }
                    Text(status).font(.footnote)
                    Text("AirDrop sends full original videos, including audio, metadata and footage outside your marks. Photos edits are bypassed.").font(.footnote).foregroundStyle(.secondary)
                }
                Section("Playback order · tap a thumbnail to edit") {
                    ForEach(shots) { shot in
                        HStack {
                            Button {
                                editing = shot.id
                            } label: {
                                Image(uiImage:shot.thumbnail).resizable().scaledToFill()
                                    .frame(width:62,height:84).clipped().cornerRadius(7)
                            }.buttonStyle(.borderless).accessibilityLabel("Edit shot")
                            VStack(alignment:.leading) {
                                Text(shot.video ? "Video" : "Photo").bold()
                                Text(String(format:"%.2f s",shot.seconds))
                                if shot.video { Text(String(format:"From %.2f s",shot.start)).font(.caption) }
                            }
                            Spacer()
                            Toggle("Keep",isOn:Binding(get:{ shot.keep },set:{ value in
                                if let i = shots.firstIndex(where:{$0.id == shot.id}) { shots[i].keep = value }
                            })).labelsHidden().disabled(!shot.keep && kept.count >= 25)
                        }
                    }.onMove { shots.move(fromOffsets:$0,toOffset:$1) }
                }
            }
            .navigationTitle("Reel director")
            .toolbar { EditButton() }
            .safeAreaInset(edge:.bottom) {
                Button(String(format:"Share full sources · %d shots · %.1f s",kept.count,kept.reduce(0){$0+$1.seconds})) {
                    Task { await prepare() }
                }.buttonStyle(.borderedProminent).disabled(kept.isEmpty).padding().background(.regularMaterial)
            }
            .disabled(busy)
            .confirmationDialog("Replace this sequence?",isPresented:$confirm) {
                Button("Rescan and replace edits",role:.destructive) { Task { await scan() } }
            }
            .sheet(isPresented:Binding(get:{editing != nil},set:{if !$0 { editing = nil }})) {
                if let i = shots.firstIndex(where:{$0.id == editing}) { TrimView(shot:$shots[i]) }
            }
            .sheet(item:$package) { file in SharePackage(file:file) }
        }
    }

    @MainActor private func scan() async {
        busy = true
        defer { busy = false }
        let auth = await PHPhotoLibrary.requestAuthorization(for:.readWrite)
        guard auth == .authorized || auth == .limited else {
            status = "Allow Photos access in Settings to find moments."
            return
        }
        let assets = LocalMedia.candidates(from:from,through:through)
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
        shots = selected + ranked.dropFirst(15)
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
    @Binding var shot: Shot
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
            .toolbar { Button("Done") { dismiss() } }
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
