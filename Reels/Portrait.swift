import AppKit
import Vision

import CoreImage


guard (4...6).contains(CommandLine.arguments.count) else { fatalError("Usage: Portrait input output-directory title") }
let input = URL(fileURLWithPath:CommandLine.arguments[1])
let output = URL(fileURLWithPath:CommandLine.arguments[2])
let title = CommandLine.arguments[3]
let mode = CommandLine.arguments.count >= 5 ? CommandLine.arguments[4] : ""
let style = CommandLine.arguments.count == 6 ? CommandLine.arguments[5] : "plain"
let tracked = mode.hasPrefix("track:")
let stationary = mode == "stationary" || mode.hasPrefix("quad:") || tracked
let fixed: [CGFloat] = mode.hasPrefix("quad:") ? mode.dropFirst(5).split(separator:",",omittingEmptySubsequences:false).map { CGFloat(Double($0) ?? .nan) } : []
func checkQuad(_ quad:[CGFloat]) {
    guard quad.count == 8, quad.allSatisfy({ $0.isFinite && $0 >= 0 && $0 <= 1 }) else { fatalError("Expected eight normalized corner coordinates") }
    let p = (0..<4).map { CGPoint(x:quad[$0*2],y:quad[$0*2+1]) }
    let turns = (0..<4).map { i -> CGFloat in
        let a = p[i], b = p[(i+1)%4], c = p[(i+2)%4]
        return (b.x-a.x)*(c.y-b.y)-(b.y-a.y)*(c.x-b.x)
    }
    guard turns.allSatisfy({$0 > 0.0001}) else { fatalError("Corners must form a convex clockwise quadrilateral in top-left coordinates") }
}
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
var track = [[CGFloat]]()
if tracked {
    let url = URL(fileURLWithPath:String(mode.dropFirst(6)))
    track = try JSONDecoder().decode([[CGFloat]].self,from:Data(contentsOf:url))
    guard track.count == files.count else { fatalError("Frame count mismatch") }
    track.forEach(checkQuad)
} else if mode.hasPrefix("quad:") { checkQuad(fixed) }
// Score fixed title bands across sampled frames, not independently per frame.
var titleY: CGFloat = 0.60
if stationary && fixed.isEmpty && !tracked {
    let bands: [CGFloat] = [0.36,0.48,0.60,0.72]
    var observations = bands.map { _ in [Double]() }
    let probe = VNGeneratePersonSegmentationRequest()
    probe.qualityLevel = .balanced
    probe.outputPixelFormat = kCVPixelFormatType_OneComponent8
    for i in stride(from:0,to:files.count,by:max(1,files.count/12)) {
        try autoreleasepool {
            guard let image = CIImage(contentsOf:files[i]) else { return }
            try VNImageRequestHandler(ciImage:image,options:[:]).perform([probe])
            guard let b = probe.results?.first?.pixelBuffer else { return }
            CVPixelBufferLockBaseAddress(b,.readOnly)
            defer { CVPixelBufferUnlockBaseAddress(b,.readOnly) }
            let w = CVPixelBufferGetWidth(b), h = CVPixelBufferGetHeight(b), stride = CVPixelBufferGetBytesPerRow(b)
            guard let bytes = CVPixelBufferGetBaseAddress(b)?.assumingMemoryBound(to:UInt8.self) else { return }
            for (j,y) in bands.enumerated() {
                let lo = max(0,Int((1-y-0.055)*CGFloat(h))), hi = min(h,Int((1-y+0.055)*CGFloat(h)))
                var covered = 0, count = 0
                for row in lo..<hi {
                    for x in (w/10)..<(w-w/10) { covered += bytes[row*stride+x] > 127 ? 1 : 0; count += 1 }
                }
                if count > 0 { observations[j].append(Double(covered)/Double(count)) }
            }
        }
    }
    func score(_ v:[Double]) -> Double {
        guard let low = v.min(), let high = v.max(), !v.isEmpty else { return -100 }
        let mean = v.reduce(0,+)/Double(v.count)
        return 2*(high-low) + min(high,0.35) - 2*max(0,mean-0.30) - max(0,low-0.15)
    }
    if let best = bands.indices.max(by:{score(observations[$0]) < score(observations[$1])}) {
        titleY = bands[best]
    }
}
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
let quad = tracked ? track[index] : fixed
let w = frame.width
let h = quad.isEmpty ? frame.height : w * 0.48
let bounds = CGRect(x:0,y:0,width:w,height:h)
let canvas = NSImage(size:bounds.size)
canvas.lockFocus()
let road = style == "road", graffiti = style == "graffiti", board = style == "billboard"
let lines = (road || board) ? title.components(separatedBy:"|") : [title]
let phase = CGFloat(index)/CGFloat(max(1,files.count-1))
let card = min(lines.count-1,index*lines.count/files.count)
if board {
    let colors:[NSColor] = [.init(srgbRed:0.035,green:0.10,blue:0.18,alpha:1),
                            .init(srgbRed:0.51,green:0.08,blue:0.11,alpha:1)]
    colors[card%2].setFill()
    NSBezierPath(rect:bounds).fill()
    NSColor.systemYellow.setFill()
    NSBezierPath(rect:CGRect(x:0,y:0,width:w,height:h*0.045)).fill()
}
func lettering(_ value:String,_ y:CGFloat) {
    var size = min(w * 0.19,h * 0.48)
    var word:NSAttributedString
    repeat {
        var attrs:[NSAttributedString.Key:Any] = [
            .font:NSFont.systemFont(ofSize:size,weight:.black),
            .foregroundColor:graffiti ? NSColor.systemYellow : NSColor.white]
        if graffiti {
            attrs[.obliqueness] = 0.23
            attrs[.strokeWidth] = -5
            attrs[.strokeColor] = NSColor.black
            let shadow = NSShadow()
            shadow.shadowColor = NSColor.systemPink
            shadow.shadowOffset = NSSize(width:size*0.045,height: -size*0.065)
            attrs[.shadow] = shadow
        }
        word = NSAttributedString(string:value,attributes:attrs)
        size *= 0.92
    } while word.size().width > w*0.87 && size > 1
    word.draw(at:NSPoint(x:(w-word.size().width)/2,y:y-word.size().height/2))
}
if road {
    for (i,line) in lines.enumerated() {
        let pos = (0.80 + CGFloat(i)*0.61) - phase*(0.60 + CGFloat(lines.count-1)*0.61)
        lettering(line.uppercased(),pos*h)
    }
} else {
    let rise = movie && !stationary ? min(1,CGFloat(index)/12) : 1
    let baseY:CGFloat = stationary ? titleY : (0.48+0.12*rise)
    lettering(lines[card],h*(quad.isEmpty ? baseY : 0.5))
}
if graffiti || road {
    // Stable paint wear in surface coordinates, before the perspective warp.
    let cg = NSGraphicsContext.current!.cgContext
    cg.setBlendMode(.clear)
    var seed:UInt64 = 55
    func next() -> CGFloat {
        seed = seed &* 6364136223846793005 &+ 1
        return CGFloat(seed >> 32)/4294967296
    }
    for _ in 0..<2300 {
        cg.fill(CGRect(x:w*next(),y:h*next(),width:w*(0.001+0.007*next()),height:h*0.003))
    }
}
canvas.unlockFocus()
guard let encoded = canvas.tiffRepresentation, let text = CIImage(data:encoded) else { fatalError("Title failed") }
var layer = text.transformed(by:CGAffineTransform(scaleX:frame.width/text.extent.width,y:frame.height/text.extent.height))

if !quad.isEmpty {
    // Warp the full title canvas to a user-specified planar surface.
    func corner(_ i:Int) -> CIVector {
        CIVector(x:frame.minX+quad[i*2]*frame.width,y:frame.minY+(1-quad[i*2+1])*frame.height)
    }
    layer = layer.applyingFilter("CIPerspectiveTransform",parameters:[
        "inputTopLeft":corner(0),"inputTopRight":corner(1),
        "inputBottomRight":corner(2),"inputBottomLeft":corner(3)])
}
if road || graffiti {
    let detail = source.applyingFilter("CIColorControls",parameters:[
        kCIInputSaturationKey:0.0,kCIInputContrastKey:0.45,kCIInputBrightnessKey:0.22])
    let paint = layer.applyingFilter("CIMultiplyCompositing",parameters:[kCIInputBackgroundImageKey:detail])
    layer = paint.applyingFilter("CIColorMatrix",parameters:["inputAVector":CIVector(x:0,y:0,z:0,w:0.85)])
}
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
