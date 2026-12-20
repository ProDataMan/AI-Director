import Foundation
import Photos
import SwiftUI
import UIKit

struct PackageFile: Identifiable {
    let id: URL
}

struct SharePackage: UIViewControllerRepresentable {
    let file: PackageFile
    func makeUIViewController(context: Context) -> UIActivityViewController {
        let sheet = UIActivityViewController(activityItems:[file.id],applicationActivities:nil)
        sheet.completionWithItemsHandler = { _,_,_,_ in try? FileManager.default.removeItem(at:file.id) }
        return sheet
    }
    func updateUIViewController(_ controller: UIActivityViewController, context: Context) {}
}

enum ReferenceError: LocalizedError {
    case unavailable
    var errorDescription:String? { "Check Photos access, keep the recording local and remove it from the selected shots, or detach the reference." }
}

enum Transfer {
    static func stage(_ shots: [Shot], directions: [Cue], referenceID:String? = nil, editBrief:String? = nil) async throws -> URL {
        let fm = FileManager.default
        let folder = fm.temporaryDirectory.appendingPathComponent("Reel-" + UUID().uuidString,isDirectory:true)
        var complete = false
        try fm.createDirectory(at:folder,withIntermediateDirectories:false)
        defer { if !complete { try? fm.removeItem(at:folder) } }
        var entries: [PackageWriter.Entry] = []
        for (i,shot) in shots.enumerated() {
            try Task.checkCancellation()
            guard let asset = shot.asset else { throw CocoaError(.fileReadUnknown) }
            let stem = String(format:"%03d",i+1)
            let name: String
            if shot.video {
                // Match the original timeline used for discovery and playback.
                guard let resource = PHAssetResource.assetResources(for:asset).first(where: { $0.type == .video })
                else { throw CocoaError(.fileReadUnknown) }
                let ext = (resource.originalFilename as NSString).pathExtension.lowercased()
                guard ["mov","mp4","m4v"].contains(ext) else { throw CocoaError(.fileReadUnsupportedScheme) }
                name = stem + "." + ext
                let options = PHAssetResourceRequestOptions()
                options.isNetworkAccessAllowed = false
                try await PHAssetResourceManager.default().writeData(for:resource,
                    toFile:folder.appendingPathComponent(name),options:options)
            } else {
                name = stem + ".jpg"
                let url = folder.appendingPathComponent(name)
                guard let image = await LocalMedia.photo(asset,full:true),
                      let jpeg = image.jpegData(compressionQuality:0.95)
                else { throw CocoaError(.fileReadUnknown) }
                try jpeg.write(to:url)
            }
            entries.append(PackageWriter.Entry(file:name,seconds:shot.seconds,start:shot.start,effect:"cut"))
        }
        try Nearby.metadata(entries).write(to:folder.appendingPathComponent("shots.json"))
        try Nearby.metadata(directions).write(to:folder.appendingPathComponent("directions.json"))
        if let id = referenceID {
            guard !shots.contains(where: { $0.id == id }),
                  let asset = PHAsset.fetchAssets(withLocalIdentifiers:[id],options:nil).firstObject,
                  let resource = PHAssetResource.assetResources(for:asset).first(where: { $0.type == .video })
            else { throw ReferenceError.unavailable }
            let options = PHAssetResourceRequestOptions()
            options.isNetworkAccessAllowed = false
            try await PHAssetResourceManager.default().writeData(for:resource,
                toFile:folder.appendingPathComponent("reference.bin"),options:options)
        }
        let brief = (editBrief ?? "").trimmingCharacters(in:.whitespacesAndNewlines)
        if !brief.isEmpty {
            try Nearby.metadata(["text":brief]).write(to:folder.appendingPathComponent("brief.json"))
        }
        complete = true
        return folder
    }

    static func make(_ shots: [Shot], directions: [Cue], referenceID:String? = nil, editBrief:String? = nil) async throws -> PackageFile {
        let folder = try await stage(shots,directions:directions,referenceID:referenceID,editBrief:editBrief)
        let fm = FileManager.default
        let zip = fm.temporaryDirectory.appendingPathComponent(folder.lastPathComponent + ".zip",isDirectory:false)
        defer { try? fm.removeItem(at:folder) }
        do { try PackageWriter.archive(folder,to:zip) }
        catch { try? fm.removeItem(at:zip); throw error }
        return PackageFile(id:zip)
    }
}
