import AppKit
import Vision

import CoreImage


guard (4...5).contains(CommandLine.arguments.count) else { fatalError("Usage: Portrait input output-directory title") }
let input = URL(fileURLWithPath:CommandLine.arguments[1])
let output = URL(fileURLWithPath:CommandLine.arguments[2])
let title = CommandLine.arguments[3]
let stationary = CommandLine.arguments.count == 5 && CommandLine.arguments[4] == "stationary"
let sequence = VNSequenceRequestHandler()
let request = VNGeneratePersonSegmentationRequest()
request.qualityLevel = .accurate
request.outputPixelFormat = kCVPixelFormatType_OneComponent8
let context = CIContext()
try FileManager.default.createDirectory(at:output,withIntermediateDirectories:false)

let movie = input.hasDirectoryPath
let files = movie ? try FileManager.default.contentsOfDirectory(at:input,includingPropertiesForKeys:nil)
    .filter { $0.pathExtension == "png" }.sorted { $0.path < $1.path } : [input]
guard !files.isEmpty else { fatalError("No frames") }
var center:CGFloat?
for (index,file) in files.enumerated() {
try autoreleasepool {
guard let source = CIImage(contentsOf:file,options:[.applyOrientationProperty:true]) else { fatalError("Unreadable image") }
let frame = source.extent
if movie { try sequence.perform([request], on: source) }
else { try VNImageRequestHandler(ciImage:source,options:[:]).perform([request]) }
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
let rise = movie && !stationary ? min(1,CGFloat(index)/12) : 1
word.draw(at:NSPoint(x:frame.midX-word.size().width/2,y:frame.height*(stationary ? 0.60 : (0.48+0.12*rise))-word.size().height/2))
canvas.unlockFocus()
guard let encoded = canvas.tiffRepresentation, let text = CIImage(data:encoded) else { fatalError("Title failed") }
let layer = text.transformed(by:CGAffineTransform(scaleX:frame.width/text.extent.width,y:frame.height/text.extent.height))

let suffix = movie ? String(format:"-%06d",index+1) : ""
var renders = [("Subject",subject),("Behind",subject.composited(over:layer.composited(over:source)).cropped(to:frame))]
if movie {
    // Follow the weighted horizontal center of all visible people.
    let w = CVPixelBufferGetWidth(buffer), h = CVPixelBufferGetHeight(buffer)
    CVPixelBufferLockBaseAddress(buffer,.readOnly)
    defer { CVPixelBufferUnlockBaseAddress(buffer,.readOnly) }
    let stride = CVPixelBufferGetBytesPerRow(buffer)
    let bytes = CVPixelBufferGetBaseAddress(buffer)!.assumingMemoryBound(to:UInt8.self)
    var sum = 0, weighted = 0
    for y in 0..<h {
        for x in 0..<w {
            let value = Int(bytes[y*stride+x])
            sum += value
            weighted += value*x
        }
    }
    let target = sum > w*h*3 ? frame.width * (CGFloat(weighted)/CGFloat(sum)+0.5)/CGFloat(w) : (center ?? frame.midX)
    center = center.map { $0 + (target-$0)*0.14 } ?? target
    let width = min(frame.width,frame.height*9/16)
    let x = max(0,min(frame.width-width,center!-width/2))
    let rect = CGRect(x:x,y:frame.midY-width*8/9,width:width,height:width*16/9)
    let crop = source.transformed(by:CGAffineTransform(translationX:-rect.minX,y:-rect.minY))
        .transformed(by:CGAffineTransform(scaleX:1080/width,y:1080/width))
        .cropped(to:CGRect(x:0,y:0,width:1080,height:1920))
    renders.append(("Vertical",crop))
}
for (name,image) in renders {
    try context.writePNGRepresentation(of:image,to:output.appendingPathComponent(name+suffix+".png"),format:.RGBA8,colorSpace:CGColorSpace(name:CGColorSpace.sRGB)!)
}
}
}
