// swiftc -parse-as-library clip.swift -o /tmp/lrmm-audit-clip
// Only the specified Fusion window, no display, desktop fallback, audio or input.
import AppKit
import AVFoundation
import CoreImage
import ScreenCaptureKit

enum ClipError: Error { case arguments, window, capture }

final class Writer: NSObject, SCStreamOutput {
    let video: AVAssetWriter
    let track: AVAssetWriterInput
    let pixels: AVAssetWriterInputPixelBufferAdaptor
    let ci = CIContext()
    let rect: CGRect
    var first: CMTime?
    var frames = 0
    var rejected = 0
    init(url: URL, rect: CGRect) throws {
        self.rect = rect
        video = try AVAssetWriter(outputURL: url, fileType: .mov)
        let settings: [String:Any] = [AVVideoCodecKey:AVVideoCodecType.h264,
            AVVideoWidthKey:Int(rect.width), AVVideoHeightKey:Int(rect.height),
            AVVideoCompressionPropertiesKey:[AVVideoAverageBitRateKey:6000000]]
        track = AVAssetWriterInput(mediaType:.video,outputSettings:settings)
        track.expectsMediaDataInRealTime = true
        pixels = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput:track,
            sourcePixelBufferAttributes:[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA,
                kCVPixelBufferWidthKey as String:Int(rect.width),kCVPixelBufferHeightKey as String:Int(rect.height),
                kCVPixelBufferIOSurfacePropertiesKey as String:[:]])
        video.add(track)
        guard video.startWriting() else { throw ClipError.capture }
        video.startSession(atSourceTime:.zero)
    }
    func stream(_ stream: SCStream, didOutputSampleBuffer sample: CMSampleBuffer, of type: SCStreamOutputType) {
        guard type == .screen, let src = sample.imageBuffer,
              let info = (CMSampleBufferGetSampleAttachmentsArray(sample,createIfNecessary:false) as? [[SCStreamFrameInfo:Any]])?.first,
              info[.status] as? Int == SCFrameStatus.complete.rawValue else { return }
        guard track.isReadyForMoreMediaData, let pool = pixels.pixelBufferPool else { rejected += 1; return }
        var buffer: CVPixelBuffer?
        CVPixelBufferPoolCreatePixelBuffer(nil,pool,&buffer)
        let input = CIImage(cvPixelBuffer:src)
        guard input.extent.width == 1152, input.extent.height == 902, let dst=buffer else { rejected += 1; return }
        let box = CGRect(x:rect.minX,y:902-rect.maxY,width:rect.width,height:rect.height)
        ci.render(input.cropped(to:box).transformed(by:.init(translationX:-box.minX,y:-box.minY)),to:dst)
        let time = sample.presentationTimeStamp
        if first == nil { first=time }
        if pixels.append(dst,withPresentationTime:CMTimeSubtract(time,first!)) { frames += 1 }
        else { rejected += 1 }
    }
}

@main struct Clip {
    static func main() async throws {
        _ = NSApplication.shared
        let args = CommandLine.arguments
        guard args.count == 5, let id=UInt32(args[1]), let seconds=UInt64(args[2]),
              (1...20).contains(seconds), let top=Int(args[3]), (65...96).contains(top),
              args[4].hasSuffix(".mov"), !FileManager.default.fileExists(atPath:args[4]) else { throw ClipError.arguments }
        let content=try await SCShareableContent.excludingDesktopWindows(true,onScreenWindowsOnly:true)
        guard let window=content.windows.first(where: { $0.windowID == id && $0.owningApplication?.applicationName == "VMware Fusion"
            && $0.title == "Windows 11 64-bit Arm" && $0.frame.size == CGSize(width:1152,height:902) }) else {throw ClipError.window}
        let filter=SCContentFilter(desktopIndependentWindow:window)
        let config=SCStreamConfiguration()
        config.width=1152
        config.height=902
        config.capturesAudio=false
        config.showsCursor=false
        config.ignoreShadowsSingleWindow=true
        config.minimumFrameInterval=CMTime(value:1,timescale:30)
        config.pixelFormat=kCVPixelFormatType_32BGRA
        let stream=SCStream(filter:filter,configuration:config,delegate:nil)
        let queue=DispatchQueue(label:"lrmm.audit.clip")
        let writer=try Writer(url:URL(fileURLWithPath:args[4]),rect:CGRect(x:71,y:top,width:1024,height:min(768,854-top)))
        try stream.addStreamOutput(writer,type:.screen,sampleHandlerQueue:queue)
        try await stream.startCapture()
        print("capturing", Date())
        fflush(stdout)
        try await Task.sleep(nanoseconds:seconds*1000000000)
        try await stream.stopCapture()
        queue.sync { writer.track.markAsFinished() }
        await writer.video.finishWriting()
        print("written",writer.frames,"rejected",writer.rejected)
        guard writer.frames>0, writer.video.status == .completed else {throw ClipError.capture}
    }
}
