import Foundation
import Network

@main
struct CheckLinux {
    static func main() async throws {
        let port = NWEndpoint.Port(rawValue:UInt16(CommandLine.arguments[1])!)!
        let key = readLine()!
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try fm.createDirectory(at:root,withIntermediateDirectories:false)
        defer { try? fm.removeItem(at:root) }
        let bytes = Data(repeating:37,count:Nearby.chunk+11)
        try bytes.write(to:root.appendingPathComponent("001.mov"))
        try Data(#"[{"file":"001.mov","seconds":1,"start":2,"effect":"cut"}]"#.utf8)
            .write(to:root.appendingPathComponent("shots.json"))
        func connect() throws -> Wire {
            Wire(NWConnection(host:"::1",port:port,using:try Nearby.parameters(key,loopback:true)))
        }
        try Data("reference".utf8).write(to:root.appendingPathComponent("reference.bin"))
        try Data(#"{"text":"fade"}"#.utf8).write(to:root.appendingPathComponent("brief.json"))
        let upload = try await connect().upload(root,key:key)
        precondition(upload > bytes.count)
        let received = try await connect().download(to:root,key:key) { _,_ in }
        let saved = try Data(contentsOf:received)
        precondition(saved == bytes)
        try await connect().review(to:root,key:key) { _,_ in }
        let files = try fm.contentsOfDirectory(at:root,includingPropertiesForKeys:nil)
        let labels = try files.filter { $0.pathExtension=="look" }.map { try String(contentsOf:$0,encoding:.utf8) }
        precondition(Set(labels)==Set(["travel","food"]))
        print("Swift client and Python service verified both directions")
    }
}
