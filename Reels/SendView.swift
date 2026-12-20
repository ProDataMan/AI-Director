import SwiftUI
import Network

struct SendView: View {
    let shots:[Shot]
    let directions:[Cue]
    @Binding var key:String
    var referenceID:String? = nil
    var editBrief:String? = nil
    var receiving = false
    @State private var reviewBatch = false
    @State private var fraction = 0.0
    @Environment(\.dismiss) private var dismiss
    @State private var browser:NWBrowser?
    @State private var results:[NWEndpoint] = []
    @State private var message = "Searching for nearby receivers…"
    @StateObject private var radio = RadioFinder()
    @State private var scanning = false
    @State private var working = false
    @State private var attempted = false
    @State private var selected:NWEndpoint?
    @State private var task:Task<Void,Never>?

    var body: some View {
        NavigationStack {
            Form {
                Section(receiving ? "1 · Start desktop return" : "1 · Start desktop receiver") {
                    if receiving {
                        Toggle("Receive all Director versions",isOn:$reviewBatch)
                        Text("Enable for an automatic batch. All versions download for local review.").font(.caption)
                    }
                    if DataScannerViewController.isSupported {
                        Button("Scan desktop QR code") {
                            Task { @MainActor in
                                if await AVCaptureDevice.requestAccess(for:.video), DataScannerViewController.isAvailable { scanning = true }
                                else { message = "Camera unavailable. Enter the key manually." }
                            }
                        }
                    }
                    SecureField("Temporary pairing key",text:$key)
                        .textInputAutocapitalization(.never).autocorrectionDisabled()
                    Text("Keep the desktop service open and both devices awake. Only use the key shown on your own computer.")
                    Button("Forget key") { key = "" }
                }.disabled(working)
                Section(receiving ? "2 · Receive video from" : "2 · Send project to") {
                    ForEach(results,id:\.self) { endpoint in
                        if case let .service(name,_,_,_) = endpoint {
                            Button(name) { selected = endpoint }
                        }
                    }
                    if !working {
                        Button("Scan for Linux over Bluetooth") { radio.scan(receiving) }
                        if !radio.note.isEmpty { Text(radio.note).font(.footnote) }
                        ForEach(radio.found,id:\.self) { endpoint in
                            Button("Linux · \(endpoint.debugDescription)") { selected = endpoint }
                        }
                    }
                    if !working { Button("Search again") { browse() } }
                }.disabled(working)
                Section {
                    if working {
                        if fraction > 0 {
                            ProgressView(value:fraction) { Text(receiving ? "Receiving video" : "Project including cached files") }
                            Text(fraction,format:.percent).monospacedDigit()
                        } else { ProgressView() }
                    }
                    Text(message)
                    if working { Button("Cancel transfer") { task?.cancel() } }
                }
            }
            .navigationTitle("Nearby computer")
            .toolbar { Button("Done") { dismiss() }.disabled(working) }
            .interactiveDismissDisabled(working)
            .sheet(isPresented:$scanning) {
                NavigationStack {
                    PairScanner { value in
                        scanning = false
                        key = value
                        message = value.isEmpty ? "Enter the key manually." : "Key scanned. Select your computer to confirm."
                    }.toolbar { Button("Cancel") { scanning = false } }
                }
            }
            .onAppear { browse() }
            .onDisappear { radio.stop(); browser?.cancel(); task?.cancel() }
            .confirmationDialog(receiving ? "Download the selected desktop video into this app?" : "Send \(shots.count) items including JPEG photos, full videos, audio and metadata?",isPresented:Binding(
                get:{selected != nil},set:{ if !$0 { selected = nil } }), presenting:selected) { endpoint in
                Button(receiving ? "Receive video" : "Send approved project") { task = Task { await send(endpoint) } }
            }
        }
    }

    private func browse() {
        attempted = false
        browser?.cancel()
        results = []
        let parameters = NWParameters()
        parameters.includePeerToPeer = true
        let next = NWBrowser(for:.bonjour(type:receiving ? Nearby.delivery : Nearby.service,domain:nil),using:parameters)
        next.browseResultsChangedHandler = { found,_ in
            DispatchQueue.main.async {
                results = found.map { $0.endpoint }
                if !working && !attempted { message = found.isEmpty ? "No receiver found. Check Local Network access." : "Select your computer above." }
            }
        }
        next.stateUpdateHandler = { state in
            if case .failed(let error) = state {
                DispatchQueue.main.async { if !working && !attempted { message = error.localizedDescription } }
            }
        }
        browser = next
        next.start(queue:.main)
    }

    @MainActor private func send(_ endpoint:NWEndpoint) async {
        working = true
        attempted = true
        fraction = 0
        defer { working = false }
        do {
            let code = key.trimmingCharacters(in:.whitespacesAndNewlines)
            let parameters = try Nearby.parameters(code)
            if receiving {
                fraction = 0
                message = "Receiving the finished video…"
                let wire = Wire(NWConnection(to:endpoint,using:parameters))
                let folder = try FinishedStore.directory()
                let batch = reviewBatch
                let update:@Sendable (Int,Int)->Void = { count,total in
                    Task { @MainActor in fraction = Double(count)/Double(total) }
                }
                try await withTaskCancellationHandler {
                    if batch { try await wire.review(to:folder,key:code,progress:update) }
                    else { _ = try await wire.download(to:folder,key:code,progress:update) }
                } onCancel: { wire.connection.cancel() }
                message = batch ? "Verified. Tap Done to review the versions." : "Verified. Tap Done to review the video."
                key = ""
                return
            }
            message = "Preparing local copies…"
            let folder = try await Transfer.stage(shots,directions:directions,referenceID:referenceID,editBrief:editBrief)
            defer { try? FileManager.default.removeItem(at:folder) }
            try Task.checkCancellation()
            message = "Checking the desktop cache and transferring missing data…"
            let wire = Wire(NWConnection(to:endpoint,using:parameters))
            let count = try await withTaskCancellationHandler {
                try await wire.upload(folder,key:code) { count,total in
                    Task { @MainActor in fraction = Double(count)/Double(max(total,1)) }
                }
            } onCancel: { wire.connection.cancel() }
            message = "Saved in the desktop inbox. Sent " + ByteCountFormatter.string(fromByteCount:Int64(count),countStyle:.file) + " of project data."
        } catch {
            message = (Task.isCancelled ? "Cancelled." : error.localizedDescription) + " Select the computer again to resume."
        }
    }
}

import VisionKit
import AVFoundation

private struct PairScanner: UIViewControllerRepresentable {
    let received:(String) -> Void
    func makeCoordinator() -> Coordinator { Coordinator(received) }
    func makeUIViewController(context:Context) -> DataScannerViewController {
        let scanner = DataScannerViewController(recognizedDataTypes:[.barcode(symbologies:[.qr])])
        scanner.delegate = context.coordinator
        return scanner
    }
    func updateUIViewController(_ scanner:DataScannerViewController,context:Context) {
        if !scanner.isScanning {
            do { try scanner.startScanning() }
            catch { DispatchQueue.main.async { received("") } }
        }
    }
    static func dismantleUIViewController(_ scanner:DataScannerViewController,coordinator:Coordinator) {
        scanner.stopScanning()
    }
    @MainActor final class Coordinator:NSObject,DataScannerViewControllerDelegate {
        let complete:(String) -> Void
        init(_ callback:@escaping (String) -> Void) { complete = callback }
        func dataScanner(_ scanner:DataScannerViewController,didAdd items:[RecognizedItem],allItems:[RecognizedItem]) {
            for item in items {
                if case .barcode(let code) = item, let payload = code.payloadStringValue,
                   let key = Nearby.decodeQR(payload) {
                    scanner.stopScanning()
                    complete(key)
                    return
                }
            }
        }
    }
}

import AVKit
import Photos

enum FinishedStore {
    static func directory() throws -> URL {
        var url = URL.applicationSupportDirectory.appendingPathComponent("Finished",isDirectory:true)
        try FileManager.default.createDirectory(at:url,withIntermediateDirectories:true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try url.setResourceValues(values)
        return url
    }
}

struct FinishedVideos:View {
    @State private var showing = false
    @State private var key = ""
    @State private var movies:[URL] = []
    @State private var message = ""
    @State private var partials:[URL] = []
    @State private var removing:URL?
    var body:some View {
        List {
            Button("Receive from computer") { showing = true }
            Text("Videos stay in this app until you save or share them. Keep a copy on your computer.").font(.footnote)
            if !message.isEmpty { Text(message) }
            if !partials.isEmpty {
                Button("Discard interrupted downloads",role:.destructive) {
                    do { for url in partials { try FileManager.default.removeItem(at:url) }; reload() }
                    catch { message = error.localizedDescription }
                }
            }
            ForEach(movies,id:\.self) { url in
                NavigationLink { FinishedPlayer(url:url) } label: {
                    VStack(alignment:.leading) {
                        Text(title(url))
                        if let values = try? url.resourceValues(forKeys:[.contentModificationDateKey,.fileSizeKey]) {
                            Text((values.contentModificationDate?.formatted() ?? "") + " · " + ByteCountFormatter.string(fromByteCount:Int64(values.fileSize ?? 0),countStyle:.file)).font(.caption)
                        }
                    }
                }.swipeActions { Button("Delete",role:.destructive) { removing = url } }
            }
        }
        .navigationTitle("Finished videos")
        .onAppear { reload() }
        .sheet(isPresented:$showing,onDismiss:{ key = ""; reload() }) {
            SendView(shots:[],directions:[],key:$key,receiving:true)
        }
        .confirmationDialog("Remove this video from the app?",isPresented:Binding(get:{removing != nil},set:{ if !$0 { removing = nil } }),presenting:removing) { url in
            Button("Delete local copy",role:.destructive) {
                do { try FileManager.default.removeItem(at:url); try? FileManager.default.removeItem(at:url.deletingPathExtension().appendingPathExtension("look")); reload() }
                catch { message = error.localizedDescription }
            }
        }
    }
    private func title(_ url:URL) -> String {
        let stem = url.deletingPathExtension()
        let look = try? String(contentsOf:stem.appendingPathExtension("look"),encoding:.utf8)
        return (look?.capitalized ?? "Reel") + " · " + String(stem.lastPathComponent.prefix(8))
    }
    private func reload() {
        do {
            let files = try FileManager.default.contentsOfDirectory(at:FinishedStore.directory(),includingPropertiesForKeys:[.contentModificationDateKey])
            func date(_ url:URL) -> Date {
                (try? url.resourceValues(forKeys:[.contentModificationDateKey]).contentModificationDate) ?? .distantPast
            }
            movies = files.filter { $0.pathExtension == "mp4" }.sorted { date($0) > date($1) }
            partials = files.filter { $0.pathExtension == "partial" }
        } catch { message = error.localizedDescription }
    }
}

struct FinishedPlayer:View {
    let url:URL
    @State private var player:AVPlayer?
    @State private var saving = false
    @State private var message = ""
    var body:some View {
        VStack {
            VideoPlayer(player:player)
            Text(message).font(.footnote)
            HStack {
                ShareLink(item:url)
                Button("Save to Photos") {
                    saving = true
                    Task { await save() }
                }.disabled(saving)
            }.buttonStyle(.bordered)
            Text("Photos may sync with iCloud if enabled on this iPhone.").font(.caption)
        }.padding()
        .onAppear { player = AVPlayer(url:url) }
        .onDisappear { player?.pause(); player = nil }
    }
    @MainActor private func save() async {
        defer { saving = false }
        let access = await PHPhotoLibrary.requestAuthorization(for:.addOnly)
        guard access == .authorized || access == .limited else {
            message = "Photos access denied. The video is still in the app."
            return
        }
        do {
            let file = url
            try await PHPhotoLibrary.shared().performChanges {
                PHAssetCreationRequest.forAsset().addResource(with:.video,fileURL:file,options:nil)
            }
            message = "Saved to Photos."
        } catch { message = error.localizedDescription }
    }
}

import CoreBluetooth

// Explicit foreground scan. An advertisement is only an address hint.
private final class RadioFinder:NSObject,ObservableObject,CBCentralManagerDelegate {
    @Published var found:[NWEndpoint] = []
    @Published var note = ""
    private var manager:CBCentralManager?
    private var service = CBUUID(string:"701507c3-a9f0-4a41-913a-840825cb4300")
    private var timeout:DispatchWorkItem?
    func scan(_ returning:Bool) {
        stop()
        found = []
        service = CBUUID(string:returning ? "701507c3-a9f0-4a41-913a-840825cb4301" : "701507c3-a9f0-4a41-913a-840825cb4300")
        manager = CBCentralManager(delegate:self,queue:.main)
    }
    func stop() {
        timeout?.cancel()
        manager?.stopScan()
        manager?.delegate = nil
        manager = nil
    }
    func centralManagerDidUpdateState(_ central:CBCentralManager) {
        guard central.state == .poweredOn else {
            note = "Bluetooth unavailable. Use local network discovery."
            return
        }
        note = "Scanning for 12 seconds. Only pair with your own computer."
        central.scanForPeripherals(withServices:nil)
        let end = DispatchWorkItem { [weak self] in
            self?.stop()
            self?.note = "Scan complete. Video transfers use Wi-Fi."
        }
        timeout = end
        DispatchQueue.main.asyncAfter(deadline:.now()+12,execute:end)
    }
    func centralManager(_ central:CBCentralManager,didDiscover peripheral:CBPeripheral,
                        advertisementData:[String:Any],rssi RSSI:NSNumber) {
        guard let map = advertisementData[CBAdvertisementDataServiceDataKey] as? [CBUUID:Data],
              let payload = map[service],payload.count == 6 else { return }
        let b = Array(payload)
        guard b[0] == 10 || (b[0] == 172 && (16...31).contains(b[1])) || (b[0] == 192 && b[1] == 168),
              let port = NWEndpoint.Port(rawValue:UInt16(b[4])*256+UInt16(b[5])),port.rawValue >= 1024 else { return }
        let host = b.prefix(4).map { String($0) }.joined(separator:".")
        let endpoint = NWEndpoint.hostPort(host:NWEndpoint.Host(host),port:port)
        if !found.contains(endpoint) && found.count < 12 { found.append(endpoint) }
    }
}
