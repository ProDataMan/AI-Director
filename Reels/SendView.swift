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
    @State private var working = false
    @State private var selected:NWEndpoint?
    @State private var task:Task<Void,Never>?

    var body: some View {
        NavigationStack {
            Form {
                Section("1 · Run Receive.command on your Mac") {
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
