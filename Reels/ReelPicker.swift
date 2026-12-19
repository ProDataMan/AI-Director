import SwiftUI
import PhotosUI
import UniformTypeIdentifiers
import CoreTransferable
import UIKit

// Copy inside the import closure because the provider owns the source URL.
private struct VideoCopy: Transferable {
    let url: URL
    static var transferRepresentation: some TransferRepresentation {
        FileRepresentation(importedContentType: .movie) { incoming in
            let copy = FileManager.default.temporaryDirectory
                .appendingPathComponent(UUID().uuidString)
                .appendingPathExtension(incoming.file.pathExtension)
            try FileManager.default.copyItem(at: incoming.file, to: copy)
            return VideoCopy(url: copy)
        }
    }
}

private struct SaveFolder: UIViewControllerRepresentable {
    let url: URL
    func makeUIViewController(context: Context) -> UIDocumentPickerViewController {
        UIDocumentPickerViewController(forExporting: [url], asCopy: true)
    }
    func updateUIViewController(_ controller: UIDocumentPickerViewController, context: Context) {}
}

struct ReelPicker: View {
    @State private var items: [PhotosPickerItem] = []
    @State private var working = false
    @State private var folder: URL?
    @State private var showingFiles = false
    @State private var status = "Choose photos and videos in playback order."

    var body: some View {
        NavigationStack {
            Form {
                PhotosPicker(selection: $items, maxSelectionCount: 25,
                             selectionBehavior: .ordered, matching: .any(of: [.images, .videos]),
                             preferredItemEncoding: .compatible) {
                    Label("Choose shots (\(items.count)/25)", systemImage: "photo.stack")
                }
                Button("Save sequence to Files") {
                    working = true
                    Task { await prepare() }
                }.disabled(items.isEmpty)
                if working { ProgressView() }
                Text(status)
            }
            .disabled(working)
            .navigationTitle("Reels")
            .sheet(isPresented: $showingFiles, onDismiss: cleanup) {
                if let folder { SaveFolder(url: folder) }
            }
        }
    }

    private func cleanup() {
        if let folder { try? FileManager.default.removeItem(at: folder) }
        folder = nil
    }

    @MainActor private func prepare() async {
        defer { working = false }
        let fm = FileManager.default
        let destination = fm.temporaryDirectory.appendingPathComponent("Reel-\(UUID().uuidString)")
        do {
            try fm.createDirectory(at: destination, withIntermediateDirectories: false)
            folder = destination
            for (i, item) in items.enumerated() {
                status = "Preparing shot \(i + 1) of \(items.count)"
                let base = destination.appendingPathComponent(String(format: "%03d", i + 1))
                if item.supportedContentTypes.contains(where: { $0.conforms(to: .movie) }) {
                    guard let clip = try await item.loadTransferable(type: VideoCopy.self) else {
                        throw CocoaError(.fileReadCorruptFile)
                    }
                    defer { try? fm.removeItem(at: clip.url) }
                    let ext = clip.url.pathExtension.lowercased()
                    guard ["mov", "mp4", "m4v"].contains(ext) else {
                        throw CocoaError(.fileReadUnsupportedScheme)
                    }
                    try fm.moveItem(at: clip.url, to: base.appendingPathExtension(ext))
                } else {
                    guard let data = try await item.loadTransferable(type: Data.self),
                          let jpeg = UIImage(data: data)?.jpegData(compressionQuality: 0.95) else {
                        throw CocoaError(.fileReadCorruptFile)
                    }
                    try jpeg.write(to: base.appendingPathExtension("jpg"))
                }
            }
            status = "Prepared \(items.count) shots. Check Files after saving."
            showingFiles = true
        } catch {
            status += " failed. " + error.localizedDescription
            cleanup()
        }
    }
}
