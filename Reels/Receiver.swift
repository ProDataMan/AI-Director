import CoreImage
import Foundation
import Network

actor Inbox {
    private var busy = false
    let root:URL
    init(_ root:URL) { self.root = root }

    func accept(_ link:Wire,key:String) async throws {
        defer { link.connection.cancel() }
        guard !busy else { throw LinkError.busy }
        busy = true
        defer { busy = false }
        link.start()
        let timeout = Task {
            try await Task.sleep(nanoseconds:3600_000_000_000)
            link.connection.cancel()
        }
        defer { timeout.cancel() }
        let handshake = Task { try await Task.sleep(nanoseconds:30_000_000_000); link.connection.cancel() }
        defer { handshake.cancel() }
        try await link.authenticate(key,receiver:true)
        let items = try await link.receive([Nearby.Item].self)
        handshake.cancel()
        let names = Set(items.map { $0.name })
        guard (2...27).contains(items.count), names.count == items.count, names.contains("shots.json")
            else { throw LinkError.invalid }
        for item in items { try item.check() }
        let fm = FileManager.default
        let cache = root.appendingPathComponent(".cache")
        let id = UUID().uuidString
        let stage = root.appendingPathComponent(".partial-"+id)
        try fm.createDirectory(at:cache,withIntermediateDirectories:true)
        try fm.createDirectory(at:stage,withIntermediateDirectories:true)
        defer { try? fm.removeItem(at:stage) }
        for item in items {
            let path = cache.appendingPathComponent(item.digest)
            if !fm.fileExists(atPath:path.path) { fm.createFile(atPath:path.path,contents:nil) }
            let info = try path.resourceValues(forKeys:[.isRegularFileKey,.isSymbolicLinkKey,.fileSizeKey])
            guard info.isRegularFile == true, info.isSymbolicLink != true else { throw LinkError.invalid }
            let handle = try FileHandle(forWritingTo:path)
            defer { try? handle.close() }
            var offset = try handle.seekToEnd()
            if offset > UInt64(item.size) {
                try handle.truncate(atOffset:0)
                offset = 0
            }
            try await link.send(Int(offset))
            var left = item.size - Int(offset)
            while left > 0 {
                let part = try await link.read(min(left,Nearby.chunk))
                try handle.write(contentsOf:part)
                left -= part.count
            }
            try handle.close()
            guard try Nearby.digest(path) == item.digest else {
                try fm.removeItem(at:path)
                throw LinkError.damaged
            }
            try fm.copyItem(at:path,to:stage.appendingPathComponent(item.name))
        }
        let entries = try JSONDecoder().decode([PackageWriter.Entry].self,
            from:Data(contentsOf:stage.appendingPathComponent("shots.json")))
        guard (1...25).contains(entries.count), Set(entries.map { $0.file }) == names.subtracting(["shots.json","directions.json"]),
              entries.allSatisfy({ $0.start >= 0 && $0.seconds > 0 && $0.seconds <= 60 && $0.effect == "cut" })
        else { throw LinkError.invalid }
        let destination = root.appendingPathComponent("Reel-"+id)
        try fm.moveItem(at:stage,to:destination)
        print("Saved",destination.path)
        try await link.send("saved")
    }
}

@main
struct Receiver {
    static func main() async throws {
        let test = CommandLine.arguments.contains("--test")
        let fm = FileManager.default
        let root = test ? fm.temporaryDirectory.appendingPathComponent(UUID().uuidString)
            : fm.homeDirectoryForCurrentUser.appendingPathComponent("Movies/AI Director/Inbox")
        defer { if test { try? fm.removeItem(at:root) } }
        let key = Nearby.newKey()
        let inbox = Inbox(root)
        let listener = try NWListener(using:Nearby.parameters(key,loopback:test))
        if !test {
            listener.service = NWListener.Service(name:Host.current().localizedName ?? "Reel Mac",type:Nearby.service)
            print("Enter this temporary pairing key on your iPhone. Keep it private.")
            print(key)
            if let qr = try? pairingQR(key) { print(qr) }
            print("Leave this window open. Control-C stops receiving and expires the key.")
        }
        listener.newConnectionHandler = { c in
            Task {
                do { try await inbox.accept(Wire(c),key:key) }
                catch { NSLog("Transfer stopped %@",String(describing:error)) }
            }
        }
        listener.start(queue:.global())
        for _ in 0..<100 {
            if (listener.port?.rawValue ?? 0) > 0 { break }
            try await Task.sleep(nanoseconds:100_000_000)
        }
        guard let port = listener.port, port.rawValue > 0 else { throw LinkError.interrupted }
        if test {
            NSLog("Listening on port %d",Int(port.rawValue))
            try await check(root,port,key)
            listener.cancel()
        } else {
            while true { try await Task.sleep(nanoseconds:60_000_000_000) }
        }
    }

    static func check(_ root:URL,_ port:NWEndpoint.Port,_ key:String) async throws {
        let fm = FileManager.default
        let qr = try pairingQR(key)
        precondition(qr.contains("▀") && Nearby.decodeQR(Nearby.qrPrefix + key) == key && Nearby.decodeQR(key) == nil)
        let folder = root.appendingPathComponent("test")
        let cache = root.appendingPathComponent(".cache")
        try fm.createDirectory(at:folder,withIntermediateDirectories:true)
        try fm.createDirectory(at:cache,withIntermediateDirectories:true)
        let file = folder.appendingPathComponent("001.mov")
        let media = Data(repeating:42,count:Nearby.chunk*2+19)
        try media.write(to:file)
        let digest = try Nearby.digest(file)
        try media.prefix(Nearby.chunk).write(to:cache.appendingPathComponent(digest))
        for i in 0...2 {
            try await Task.sleep(nanoseconds:150_000_000)
            NSLog("Checking upload %d",i)
            let plan = [PackageWriter.Entry(file:"001.mov",seconds:2,start:i == 0 ? 1 : 3,effect:"cut")]
            let data = try Nearby.metadata(plan)
            try data.write(to:folder.appendingPathComponent("shots.json"))
            let wire = Wire(NWConnection(host:"::1",port:port,using:try Nearby.parameters(key,loopback:true)))
            let sent = try await wire.upload(folder,key:key)
            precondition(sent == [media.count-Nearby.chunk+data.count,data.count,0][i])
        }
        try await Task.sleep(nanoseconds:150_000_000)
        let other = Nearby.newKey()
        let wrong = Wire(NWConnection(host:"::1",port:port,using:try Nearby.parameters(other,loopback:true)))
        do { _ = try await wrong.upload(folder,key:other); fatalError("Wrong key accepted") }
        catch { print("Different session key rejected") }
        print("Resume, changed timing and identical resend passed")
    }
}

// Render in the terminal only. No secret image in Downloads or Quick Look.
func pairingQR(_ key:String) throws -> String {
    guard let filter = CIFilter(name:"CIQRCodeGenerator") else { throw LinkError.invalid }
    filter.setValue(Data((Nearby.qrPrefix + key).utf8),forKey:"inputMessage")
    guard let image = filter.outputImage else { throw LinkError.invalid }
    let bounds = image.extent.insetBy(dx:-4,dy:-4)
    let width = Int(bounds.width)
    var pixels = [UInt8](repeating:255,count:4*width*width)
    let tile = image.composited(over:CIImage(color:.white)).cropped(to:bounds)
    pixels.withUnsafeMutableBytes { raw in
        CIContext().render(tile,toBitmap:raw.baseAddress!,rowBytes:4*width,bounds:bounds,format:.RGBA8,colorSpace:CGColorSpaceCreateDeviceRGB())
    }
    var lines = [String]()
    for y in stride(from:width-1,through:0,by:-2) {
        var line = ""
        for x in 0..<width {
            let top = pixels[4*(y*width+x)] > 127
            let bottom = y == 0 || pixels[4*((y-1)*width+x)] > 127
            line += top ? (bottom ? "█" : "▀") : (bottom ? "▄" : " ")
        }
        lines.append(line)
    }
    return "\u{1b}[97;40m" + lines.joined(separator:"\n") + "\u{1b}[0m"
}
