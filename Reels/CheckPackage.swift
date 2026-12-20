import Foundation

@main
enum CheckPackage {
    static func main() throws {
        let folder = URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        let entries = [
            PackageWriter.Entry(file:"001.jpg",seconds:3.5,start:0,effect:"cut"),
            PackageWriter.Entry(file:"002.mov",seconds:1.25,start:1.5,effect:"cut")
        ]
        try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true)
        for entry in entries {
            try Data("fixture".utf8).write(to:folder.appendingPathComponent(entry.file))
        }
        try JSONEncoder().encode(entries).write(to:folder.appendingPathComponent("shots.json"))
        try PackageWriter.archive(folder,to:URL(fileURLWithPath:CommandLine.arguments[2]))
    }
}
