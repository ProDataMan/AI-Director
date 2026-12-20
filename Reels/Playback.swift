import AVFoundation
import SwiftUI

private final class PlayerSurface: UIView {
    override class var layerClass: AnyClass { AVPlayerLayer.self }
    var video: AVPlayerLayer { layer as! AVPlayerLayer }
}

private struct FramePlayer: UIViewRepresentable {
    let player: AVPlayer
    func makeUIView(context: Context) -> PlayerSurface {
        let view = PlayerSurface()
        view.video.videoGravity = .resizeAspectFill
        view.video.player = player
        return view
    }
    func updateUIView(_ view: PlayerSurface, context: Context) { view.video.player = player }
}

struct ReelPlayback: View {
    let project: ReelDraft
    let sources: [String:Shot]
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var phase
    @State private var player = AVPlayer()
    @State private var playhead = 0.0
    @State private var playing = true
    @State private var ready = false
    @State private var failure = ""
    @State private var muted = false
    @State private var scrubbing = false
    @State private var request = UUID()
    @State private var photo: UIImage?
    private var sequence: [Segment] { project.timeline }
    private var total: Double { sequence.last?.end ?? 0 }
    private var current: Segment? { sequence.first { playhead < $0.end } ?? sequence.last }

    var body: some View {
        VStack(spacing:12) {
            HStack {
                Button("Done") { dismiss() }
                Spacer()
                Text(String(format:"%.1f / %.1f s",playhead,total)).monospacedDigit()
                Spacer()
                Button { muted.toggle(); player.isMuted = muted } label: {
                    Image(systemName:muted ? "speaker.slash.fill":"speaker.wave.2.fill")
                }.accessibilityLabel("Toggle preview audio")
            }
            if let segment = current {
                GeometryReader { geo in
                    let width = min(geo.size.width, geo.size.height * 9/16)
                    ZStack {
                        Color.black
                        if ready {
                            Group {
                                if let photo {
                                    Image(uiImage:photo).resizable().scaledToFill()
                                } else { FramePlayer(player:player) }
                            }.frame(width:width,height:width*16/9).clipped()
                            .opacity(opacity(segment))
                        } else if failure.isEmpty { ProgressView() }
                        else { Text(failure).padding() }
                    }.frame(width:width,height:width*16/9)
                    .frame(maxWidth:.infinity,maxHeight:.infinity)
                }
            }
            Slider(value:$playhead,in:0...max(0.1,total)) { dragging in
                scrubbing = dragging
                player.pause()
                if !dragging { request = UUID() }
            }
            HStack {
                Button { jump(-1) } label: { Image(systemName:"backward.end.fill") }
                Spacer()
                Button {
                    if playhead >= total || !failure.isEmpty {
                        if playhead >= total { playhead = 0 }
                        playing = true
                        request = UUID()
                    } else {
                        playing.toggle()
                        if ready && photo == nil { playing ? player.play() : player.pause() }
                    }
                } label: { Image(systemName:playing ? "pause.fill":"play.fill") }
                Spacer()
                Button { jump(1) } label: { Image(systemName:"forward.end.fill") }
            }.font(.title).padding(.horizontal,40)
        }
        .padding().preferredColorScheme(.dark).background(Color.black)
        .onAppear { muted = project.muted }
        .onDisappear { playing = false; player.pause(); player.replaceCurrentItem(with:nil) }
        .onChange(of:phase) { _, next in if next != .active { playing = false; player.pause() } }
        .task(id:request) { await runSegment() }
    }

    private func opacity(_ segment: Segment) -> Double {
        guard project.fades && playing && !scrubbing else { return 1 }
        let edge = min(playhead-segment.offset, segment.end-playhead)
        return max(0,min(1,edge/min(0.20,segment.mark.seconds/3)))
    }

    private func jump(_ delta: Int) {
        guard let i = sequence.firstIndex(where:{$0.id == current?.id}) else { return }
        playhead = sequence[max(0,min(sequence.count-1,i+delta))].offset
        request = UUID()
    }

    @MainActor private func runSegment() async {
        player.pause()
        player.replaceCurrentItem(with:nil)
        ready = false
        photo = nil
        failure = ""
        guard let part = current, let shot = sources[part.id] else { return }
        if shot.video {
            guard let asset = await LocalMedia.video(shot.asset) else {
                if !Task.isCancelled { failure = "Video unavailable locally"; playing = false }
                return
            }
            guard !Task.isCancelled else { return }
            let item = AVPlayerItem(asset:asset)
            item.forwardPlaybackEndTime = CMTime(seconds:part.mark.start+part.mark.seconds,preferredTimescale:600)
            player.replaceCurrentItem(with:item)
            player.isMuted = muted
            let target = CMTime(seconds:part.sourceTime(playhead),preferredTimescale:600)
            let success = await player.seek(to:target,toleranceBefore:.zero,toleranceAfter:.zero)
            guard !Task.isCancelled else { return }
            guard success else { failure = "Could not seek. Tap play to retry."; playing = false; return }
            if playing && !scrubbing { player.play() }
        } else {
            photo = shot.thumbnail
        }
        ready = true
        let token = request
        let ended = NotificationCenter.default.addObserver(forName:.AVPlayerItemDidPlayToEndTime,
            object:player.currentItem, queue:.main) { _ in
                Task { @MainActor in
                    guard token == request, shot.video, playing, !scrubbing, current?.id == part.id else { return }
                    playhead = part.end
                    if part.end >= total { playing = false } else { request = UUID() }
                }
            }
        defer { NotificationCenter.default.removeObserver(ended) }
        var last = ProcessInfo.processInfo.systemUptime
        while !Task.isCancelled {
            do { try await Task.sleep(for:.milliseconds(25)) } catch { return }
            let now = ProcessInfo.processInfo.systemUptime
            defer { last = now }
            guard playing && !scrubbing else { continue }
            if shot.video {
                if player.currentItem?.status == .failed {
                    failure = "Playback failed"; ready = false; playing = false; return
                }
                let time = player.currentTime().seconds
                guard time.isFinite else { continue }
                playhead = min(part.end,max(part.offset,part.offset+time-part.mark.start))
            } else { playhead = min(part.end,playhead+now-last) }
            if part.end-playhead < 0.002 {
                player.pause()
                playhead = part.end
                if part.end >= total {
                    playing = false
                } else { request = UUID() }
                return
            }
        }
    }
}
