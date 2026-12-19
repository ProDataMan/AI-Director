import Foundation
import AVFoundation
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

enum Transfer {
    struct Entry: Codable {
        let file: String
        let seconds: Double
        let start: Double
        let effect: String
    }

    static func archive(_ folder: URL, to destination: URL) throws {
        var problem: NSError?
        var copyProblem: Error?
        NSFileCoordinator().coordinate(readingItemAt:folder,options:.forUploading,error:&problem) { snapshot in
            do { try FileManager.default.copyItem(at:snapshot,to:destination) }
            catch { copyProblem = error }
        }
        if let problem { throw problem }
        if let copyProblem { throw copyProblem }
    }

    static func make(_ shots: [Shot]) async throws -> PackageFile {
        let fm = FileManager.default
        let folder = fm.temporaryDirectory.appendingPathComponent("Reel-" + UUID().uuidString,isDirectory:true)
        let zip = folder.appendingPathExtension("zip")
        try fm.createDirectory(at:folder,withIntermediateDirectories:false)
        defer { try? fm.removeItem(at:folder) }
        var entries: [Entry] = []
        for (i,shot) in shots.enumerated() {
            let name = String(format:"%03d",i+1) + (shot.video ? ".mov" : ".jpg")
            let url = folder.appendingPathComponent(name)
            if shot.video {
                guard let source = await LocalMedia.video(shot.asset),
                      let exporter = AVAssetExportSession(asset:source,presetName:AVAssetExportPresetHighestQuality)
                else { throw CocoaError(.fileReadUnknown) }
                exporter.timeRange = CMTimeRange(start:CMTime(seconds:shot.start,preferredTimescale:600),
                                                 duration:CMTime(seconds:shot.seconds,preferredTimescale:600))
                exporter.metadata = []
                try await exporter.export(to:url,as:.mov)
            } else {
                guard let image = await LocalMedia.photo(shot.asset,full:true),
                      let jpeg = image.jpegData(compressionQuality:0.95)
                else { throw CocoaError(.fileReadUnknown) }
                try jpeg.write(to:url)
            }
            entries.append(Entry(file:name,seconds:shot.seconds,start:0,effect:"cut"))
        }
        try JSONEncoder().encode(entries).write(to:folder.appendingPathComponent("shots.json"))
        do { try archive(folder,to:zip) }
        catch { try? fm.removeItem(at:zip); throw error }
        return PackageFile(id:zip)
    }
}
