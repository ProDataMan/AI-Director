import AppKit
import Vision
import CoreImage

// One still per invocation. Preserve orientation and source pixels.
guard CommandLine.arguments.count == 4 else { fatalError("Usage: Portrait input output-directory title") }
let input = URL(fileURLWithPath:CommandLine.arguments[1])
let output = URL(fileURLWithPath:CommandLine.arguments[2])
let title = CommandLine.arguments[3]
guard let source = CIImage(contentsOf:input,options:[.applyOrientationProperty:true]) else { fatalError("Unreadable image") }
let frame = source.extent
let request = VNGeneratePersonSegmentationRequest()
request.qualityLevel = .accurate
request.outputPixelFormat = kCVPixelFormatType_OneComponent8
try VNImageRequestHandler(ciImage:source,options:[:]).perform([request])
guard let buffer = request.results?.first?.pixelBuffer else { fatalError("No mask") }
let raw = CIImage(cvPixelBuffer:buffer)
let mask = raw.transformed(by:CGAffineTransform(scaleX:frame.width/raw.extent.width,y:frame.height/raw.extent.height))
let clear = CIImage(color:.clear).cropped(to:frame)
let subject = source.applyingFilter("CIBlendWithMask",parameters:[kCIInputBackgroundImageKey:clear,kCIInputMaskImageKey:mask])
let canvas = NSImage(size:frame.size)
canvas.lockFocus()
var size = frame.width * 0.17
var word:NSAttributedString
repeat {
    word = NSAttributedString(string:title,attributes:[.font:NSFont.systemFont(ofSize:size,weight:.black),.foregroundColor:NSColor.white])
    size *= 0.9
} while word.size().width > frame.width*0.92 && size > 1
word.draw(at:NSPoint(x:frame.midX-word.size().width/2,y:frame.height*0.60-word.size().height/2))
canvas.unlockFocus()
guard let encoded = canvas.tiffRepresentation, let text = CIImage(data:encoded) else { fatalError("Title failed") }
let layer = text.transformed(by:CGAffineTransform(scaleX:frame.width/text.extent.width,y:frame.height/text.extent.height))
let context = CIContext()
try FileManager.default.createDirectory(at:output,withIntermediateDirectories:false)
for (name,image) in [("Subject",subject),("Behind",subject.composited(over:layer.composited(over:source)))] {
    try context.writePNGRepresentation(of:image.cropped(to:frame),to:output.appendingPathComponent(name+".png"),format:.RGBA8,colorSpace:CGColorSpace(name:CGColorSpace.sRGB)!)
}
