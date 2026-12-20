import Foundation
import Vision
import CoreImage

struct Candidate: Encodable {
    let quad: [Double]
    let confidence: Float
}
struct Sample: Encodable {
    let candidates: [Candidate]
    let luma: [UInt8]
}

let context = CIContext()
func inspect(_ image: CIImage) throws -> Sample {
    let request = VNDetectRectanglesRequest()
    request.maximumObservations = 12
    request.minimumAspectRatio = 0.12
    request.minimumSize = 0.08
    request.minimumConfidence = 0.55
    request.quadratureTolerance = 30
    try VNImageRequestHandler(ciImage:image,options:[:]).perform([request])
    var candidates = [Candidate]()
    for observation in request.results ?? [] {
        let corners = [observation.topLeft,observation.topRight,observation.bottomRight,observation.bottomLeft]
        var q = [Double]()
        for corner in corners {
            q.append(Double(corner.x))
            q.append(1-Double(corner.y))
        }
        candidates.append(Candidate(quad:q,confidence:observation.confidence))
    }
    let small = image.transformed(by:CGAffineTransform(scaleX:16/image.extent.width,y:16/image.extent.height))
    var pixels = [UInt8](repeating:0,count:256)
    pixels.withUnsafeMutableBytes { raw in
        context.render(small,toBitmap:raw.baseAddress!,rowBytes:16,
                       bounds:CGRect(x:0,y:0,width:16,height:16),format:.L8,
                       colorSpace:CGColorSpaceCreateDeviceGray())
    }
    return Sample(candidates:candidates,luma:pixels)
}

let folder = URL(fileURLWithPath:CommandLine.arguments[1])
let files = try FileManager.default.contentsOfDirectory(at:folder,includingPropertiesForKeys:nil)
    .filter { $0.pathExtension == "png" }.sorted { $0.path < $1.path }
var results = [Sample]()
for file in files {
    try autoreleasepool {
        guard let image = CIImage(contentsOf:file) else { throw CocoaError(.fileReadCorruptFile) }
        results.append(try inspect(image))
    }
}
FileHandle.standardOutput.write(try JSONEncoder().encode(results))
