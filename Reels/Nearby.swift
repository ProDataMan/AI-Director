import Foundation
import Network
import Security
import CryptoKit

enum LinkError: LocalizedError {
    case invalid, interrupted, busy, damaged
    var errorDescription: String? {
        switch self {
        case .invalid: return "Invalid project or pairing key."
        case .interrupted: return "Transfer interrupted. Check the receiver and key, then retry."
        case .busy: return "The Mac is busy. Retry when the current transfer finishes."
        case .damaged: return "The copy did not match the source. Retry this transfer."
        }
    }
}

struct Nearby {
    static let service = "_reeldirector._tcp"
    static let chunk = 1024 * 1024
    static func metadata<T:Encodable>(_ value:T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = .sortedKeys
        return try encoder.encode(value)
    }
    static let qrPrefix = "ReelDirector-v1:"
    static func decodeQR(_ payload:String) -> String? {
        guard payload.hasPrefix(qrPrefix) else { return nil }
        let key = String(payload.dropFirst(qrPrefix.count))
        return Data(base64Encoded:key)?.count == 16 ? key : nil
    }
    static func newKey() -> String {
        SymmetricKey(size:.bits128).withUnsafeBytes { Data($0).base64EncodedString() }
    }
    static func parameters(_ code:String, loopback:Bool = false) throws -> NWParameters {
        guard let data = Data(base64Encoded:code), data.count == 16 else { throw LinkError.invalid }
        let tls = NWProtocolTLS.Options()
        let options = tls.securityProtocolOptions
        let identity = Data("ReelDirector-v1".utf8)
        sec_protocol_options_set_tls_resumption_enabled(options,false)
        sec_protocol_options_set_tls_tickets_enabled(options,false)
        sec_protocol_options_add_pre_shared_key(options,
            data.withUnsafeBytes { DispatchData(bytes:$0) as __DispatchData },
            identity.withUnsafeBytes { DispatchData(bytes:$0) as __DispatchData })
        sec_protocol_options_set_min_tls_protocol_version(options,.TLSv12)
        sec_protocol_options_set_max_tls_protocol_version(options,.TLSv12)
        guard let suite = tls_ciphersuite_t(rawValue:0x00A8) else { throw LinkError.invalid }
        sec_protocol_options_append_tls_ciphersuite(options,suite)
        let config = NWParameters(tls:tls,tcp:NWProtocolTCP.Options())
        if loopback { return config }
        config.includePeerToPeer = true
        config.prohibitedInterfaceTypes = [.cellular]
        return config
    }
    static func digest(_ file:URL) throws -> String {
        let stream = try FileHandle(forReadingFrom:file)
        defer { try? stream.close() }
        var hash = SHA256()
        while let data = try stream.read(upToCount:chunk), !data.isEmpty { hash.update(data:data) }
        return hash.finalize().map { String(format:"%02x",$0) }.joined()
    }
    struct Item: Codable {
        let name:String
        let size:Int
        let digest:String
        func check() throws {
            guard size > 0, size <= 64 * 1024 * 1024 * 1024,
                  digest.utf8.count == 64, digest.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
                  name.range(of:#"^(00[1-9]|01[0-9]|02[0-5])\.(jpg|mov|mp4|m4v)\z"#,options:.regularExpression) != nil
                    || (["shots.json","directions.json"].contains(name) && size <= 65536)
            else { throw LinkError.invalid }
        }
    }
    static func inventory(_ folder:URL) throws -> [Item] {
        try FileManager.default.contentsOfDirectory(at:folder,includingPropertiesForKeys:nil)
            .sorted { $0.lastPathComponent < $1.lastPathComponent }.map { file in
                let info = try file.resourceValues(forKeys:[.fileSizeKey,.isRegularFileKey,.isSymbolicLinkKey])
                guard info.isRegularFile == true, info.isSymbolicLink != true else { throw LinkError.invalid }
                let item = Item(name:file.lastPathComponent,size:info.fileSize ?? 0,digest:try digest(file))
                try item.check()
                return item
            }
    }
}

final class Wire: @unchecked Sendable {
    let connection:NWConnection
    init(_ c:NWConnection) { connection = c }
    func start() {
        connection.stateUpdateHandler = { [weak self] state in
            if case .failed(let error) = state { NSLog("Connection failed %@",error.localizedDescription); self?.connection.cancel() }
            if case .waiting(let error) = state { NSLog("Connection waiting %@",error.localizedDescription) }
            if case .waiting = state { self?.connection.cancel() }
        }
        connection.start(queue:DispatchQueue.global(qos:.utility))
    }
    func write(_ data:Data) async throws {
        try await withCheckedThrowingContinuation { (cont:CheckedContinuation<Void,Error>) in
            connection.send(content:data,completion:.contentProcessed { err in
                if err != nil { cont.resume(throwing:LinkError.interrupted) }
                else { cont.resume() }
            })
        }
    }
    func read(_ count:Int) async throws -> Data {
        var result = Data()
        while result.count < count {
            let remaining = count-result.count
            let bytes:Data = try await withCheckedThrowingContinuation { cont in
                connection.receive(minimumIncompleteLength:1,maximumLength:remaining) { data,_,_,_ in
                    if let data, !data.isEmpty { cont.resume(returning:data) }
                    else { cont.resume(throwing:LinkError.interrupted) }
                }
            }
            result.append(bytes)
        }
        return result
    }
    func send<T:Encodable>(_ value:T) async throws {
        let data = try JSONEncoder().encode(value)
        guard data.count <= 65536 else { throw LinkError.invalid }
        try await write(withUnsafeBytes(of:UInt32(data.count).bigEndian) { Data($0) } + data)
    }
    func receive<T:Decodable>(_ type:T.Type) async throws -> T {
        let header = try await read(4)
        let n = header.reduce(0) { $0*256 + Int($1) }
        guard (1...65536).contains(n) else { throw LinkError.invalid }
        return try JSONDecoder().decode(type,from:try await read(n))
    }
    // Authenticate both endpoints before disclosing filenames or cache state.
    func authenticate(_ code:String, receiver:Bool) async throws {
        guard let bytes = Data(base64Encoded:code), bytes.count == 16 else { throw LinkError.invalid }
        let key = HKDF<SHA256>.deriveKey(inputKeyMaterial:SymmetricKey(data:bytes),
            info:Data("ReelDirector-v1-session".utf8),outputByteCount:32)
        let nonce = SymmetricKey(size:.bits256).withUnsafeBytes { Data($0) }
        try await write(nonce)
        let peer = try await read(32)
        let transcript = receiver ? peer + nonce : nonce + peer
        let local = Data([UInt8(receiver ? 1 : 0)]) + transcript
        let remote = Data([UInt8(receiver ? 0 : 1)]) + transcript
        try await write(Data(HMAC<SHA256>.authenticationCode(for:local,using:key)))
        let proof = try await read(32)
        guard HMAC<SHA256>.isValidAuthenticationCode(proof,authenticating:remote,using:key)
            else { throw LinkError.invalid }
    }
    func upload(_ folder:URL,key:String) async throws -> Int {
        defer { connection.cancel() }
        let items = try Nearby.inventory(folder)
        start()
        try await authenticate(key,receiver:false)
        try await send(items)
        var bytes = 0
        for item in items {
            let offset = try await receive(Int.self)
            guard (0...item.size).contains(offset) else { throw LinkError.invalid }
            let stream = try FileHandle(forReadingFrom:folder.appendingPathComponent(item.name))
            defer { try? stream.close() }
            try stream.seek(toOffset:UInt64(offset))
            var left = item.size-offset
            while left > 0 {
                try Task.checkCancellation()
                guard let data = try stream.read(upToCount:min(left,Nearby.chunk)), !data.isEmpty
                    else { throw LinkError.interrupted }
                try await write(data)
                bytes += data.count
                left -= data.count
            }
        }
        guard try await receive(String.self) == "saved" else { throw LinkError.interrupted }
        return bytes
    }
}
