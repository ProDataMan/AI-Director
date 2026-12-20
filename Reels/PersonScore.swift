import Foundation
import Vision
import CoreImage

guard CommandLine.arguments.count == 2 else { fatalError("Expected sample directory") }
let folder = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let files = try FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil)
var scores: [String: Double] = [:]
for file in files where file.pathExtension == "png" {
    guard let image = CIImage(contentsOf: file) else { continue }
    let request = VNGeneratePersonSegmentationRequest()
    request.qualityLevel = .balanced
    request.outputPixelFormat = kCVPixelFormatType_OneComponent8
    try VNImageRequestHandler(ciImage: image, options: [:]).perform([request])
    guard let buffer = request.results?.first?.pixelBuffer else { continue }
    CVPixelBufferLockBaseAddress(buffer, .readOnly)
    defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
    let w = CVPixelBufferGetWidth(buffer), h = CVPixelBufferGetHeight(buffer)
    let stride = CVPixelBufferGetBytesPerRow(buffer)
    guard let bytes = CVPixelBufferGetBaseAddress(buffer)?.assumingMemoryBound(to: UInt8.self) else { continue }
    var count = 0
    for y in 0..<h {
        for x in 0..<w where bytes[y * stride + x] > 127 { count += 1 }
    }
    let fraction = Double(count) / Double(w * h)
    scores[file.lastPathComponent] = fraction <= 0.65 ? fraction : 0
}
let data = try JSONEncoder().encode(scores)
print(String(decoding: data, as: UTF8.self))
