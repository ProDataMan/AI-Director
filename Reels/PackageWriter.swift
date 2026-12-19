import Foundation

enum PackageWriter {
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

}
