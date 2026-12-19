import Foundation
import Vision

// Read only the sampled JPEGs supplied on stdin. Never open the Photos library.
let input = try JSONDecoder().decode([String: Data].self, from: FileHandle.standardInput.readDataToEndOfFile())
var labels = [String: [String]]()
for (filename, jpeg) in input {
    autoreleasepool {
        let request = VNClassifyImageRequest()
        do {
            try VNImageRequestHandler(data: jpeg, options: [:]).perform([request])
            labels[filename] = (request.results ?? [])
                .filter { $0.confidence >= 0.25 }
                .prefix(8).map { $0.identifier }
        } catch {
            labels[filename] = []
        }
    }
}
FileHandle.standardOutput.write(try JSONEncoder().encode(labels))
