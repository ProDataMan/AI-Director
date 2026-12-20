import SwiftUI

@main
struct DirectorApp: App {
    var body: some Scene {
        WindowGroup {
            #if targetEnvironment(simulator)
            if ProcessInfo.processInfo.arguments.contains("--test-reel-scan") {
                ReelPicker(project:ReelDraft(name:"CI test",from:Date(timeIntervalSince1970:0),through:Date().addingTimeInterval(86400)))
            } else { Projects() }
            #else
            Projects()
            #endif
        }
    }
}

struct Projects: View {
    @State private var items: [ReelDraft] = []
    @State private var active: ReelDraft?
    @State private var message = ""

    var body: some View {
        NavigationStack {
            List {
                Button { open(ReelDraft(name:"Reel \(items.count + 1)")) } label: {
                    Label("New project",systemImage:"plus.circle.fill")
                }
                NavigationLink { FinishedVideos() } label: { Label("Finished videos",systemImage:"film") }
                if !message.isEmpty { Text(message).foregroundStyle(.orange) }
                Section("On this iPhone") {
                    ForEach(items) { draft in
                        HStack {
                            Button { active = draft } label: {
                                VStack(alignment:.leading) {
                                    Text(draft.name).font(.headline)
                                    if let date = draft.scheduled {
                                        Text("Planned " + date.formatted()).font(.caption)
                                    }
                                    if draft.published != nil { Text("Marked posted").font(.caption) }
                                    Text("\(draft.timeline.count) shots · \(draft.modified.formatted())")
                                        .font(.caption).foregroundStyle(.secondary)
                                }
                            }.buttonStyle(.borderless)
                            Spacer()
                            Button { open(draft.duplicate()) } label: {
                                Image(systemName:"plus.square.on.square")
                            }.buttonStyle(.borderless).accessibilityLabel("Duplicate " + draft.name)
                        }
                    }
                }
            }
            .navigationTitle("Reel projects")
            .onAppear { reload() }
            .fullScreenCover(item:$active,onDismiss:reload) { project in
                ReelPicker(project:project)
            }
        }
    }

    private func open(_ draft: ReelDraft) {
        do { try DraftStore.local.save(draft); active = draft }
        catch { message = error.localizedDescription }
    }
    private func reload() {
        do {
            let result = try DraftStore.local.read()
            items = result.drafts
            message = result.unreadable == 0 ? "" : "Some projects could not be read. Their files are unchanged."
        } catch { message = error.localizedDescription }
    }
}
