import SwiftUI
import Network

struct SendView: View {
    let shots:[Shot]
    let directions:[Cue]
    @Binding var key:String
    @Environment(\.dismiss) private var dismiss
    @State private var browser:NWBrowser?
    @State private var results:[NWEndpoint] = []
    @State private var message = "Searching for nearby receivers…"
    @State private var scanning = false
    @State private var working = false
    @State private var selected:NWEndpoint?
    @State private var task:Task<Void,Never>?

    var body: some View {
        NavigationStack {
            Form {
                Section("1 · Run Receive.command on your Mac") {
                    if DataScannerViewController.isSupported {
                        Button("Scan Mac QR code") {
                            Task { @MainActor in
                                if await AVCaptureDevice.requestAccess(for:.video), DataScannerViewController.isAvailable { scanning = true }
                                else { message = "Camera unavailable. Enter the key manually." }
                            }
                        }
                    }
                    SecureField("Temporary pairing key",text:$key)
                        .textInputAutocapitalization(.never).autocorrectionDisabled()
                    Text("Keep the Mac receiver open and both devices awake. Only use the key shown on your own Mac.")
                    Button("Forget key") { key = "" }
                }.disabled(working)
                Section("2 · Send project to") {
                    ForEach(results,id:\.self) { endpoint in
                        if case let .service(name,_,_,_) = endpoint {
                            Button(name) { selected = endpoint }
                        }
                    }
                    if !working { Button("Search again") { browse() } }
                }.disabled(working)
                Section {
                    if working { ProgressView() }
                    Text(message)
                    if working { Button("Cancel transfer") { task?.cancel() } }
                }
            }
            .navigationTitle("Nearby Mac")
            .toolbar { Button("Done") { dismiss() }.disabled(working) }
            .interactiveDismissDisabled(working)
            .sheet(isPresented:$scanning) {
                NavigationStack {
                    PairScanner { value in
                        scanning = false
                        key = value
                        message = value.isEmpty ? "Enter the key manually." : "Key scanned. Select your Mac to confirm."
                    }.toolbar { Button("Cancel") { scanning = false } }
                }
            }
            .onAppear { browse() }
            .onDisappear { browser?.cancel(); task?.cancel() }
            .confirmationDialog("Send \(shots.count) items including JPEG photos, full videos, audio and metadata?",isPresented:Binding(
                get:{selected != nil},set:{ if !$0 { selected = nil } }), presenting:selected) { endpoint in
                Button("Send approved project") { task = Task { await send(endpoint) } }
            }
        }
    }

    private func browse() {
        browser?.cancel()
        results = []
        let parameters = NWParameters()
        parameters.includePeerToPeer = true
        let next = NWBrowser(for:.bonjour(type:Nearby.service,domain:nil),using:parameters)
        next.browseResultsChangedHandler = { found,_ in
            DispatchQueue.main.async {
                results = found.map { $0.endpoint }
                if !working { message = found.isEmpty ? "No receiver found. Check Local Network access." : "Select your Mac above." }
            }
        }
        next.stateUpdateHandler = { state in
            if case .failed(let error) = state {
                DispatchQueue.main.async { message = error.localizedDescription }
            }
        }
        browser = next
        next.start(queue:.main)
    }

    @MainActor private func send(_ endpoint:NWEndpoint) async {
        working = true
        defer { working = false }
        do {
            let code = key.trimmingCharacters(in:.whitespacesAndNewlines)
            let parameters = try Nearby.parameters(code)
            message = "Preparing local copies…"
            let folder = try await Transfer.stage(shots,directions:directions)
            defer { try? FileManager.default.removeItem(at:folder) }
            try Task.checkCancellation()
            message = "Checking the Mac cache and transferring missing data…"
            let wire = Wire(NWConnection(to:endpoint,using:parameters))
            let count = try await withTaskCancellationHandler {
                try await wire.upload(folder,key:code)
            } onCancel: { wire.connection.cancel() }
            message = "Saved in the Mac inbox. Sent " + ByteCountFormatter.string(fromByteCount:Int64(count),countStyle:.file) + " of project data."
        } catch {
            message = (Task.isCancelled ? "Cancelled." : error.localizedDescription) + " Select the Mac again to resume."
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
