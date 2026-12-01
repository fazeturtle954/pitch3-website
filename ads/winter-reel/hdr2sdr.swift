// Convert an iPhone HDR (HLG / Dolby Vision) clip to normal SDR video using
// Apple's own tone mapping, so colors and brightness look like they do on the phone.
// Usage: swift hdr2sdr.swift <input.mov> <output.mov>
import AVFoundation

let args = CommandLine.arguments
guard args.count == 3 else { print("usage: hdr2sdr.swift in out"); exit(1) }
let src = URL(fileURLWithPath: args[1]), dst = URL(fileURLWithPath: args[2])
try? FileManager.default.removeItem(at: dst)

let asset = AVURLAsset(url: src)
let sem = DispatchSemaphore(value: 0)
var failed = false

Task {
    do {
        let comp = try await AVMutableVideoComposition.videoComposition(withPropertiesOf: asset)
        comp.colorPrimaries = AVVideoColorPrimaries_ITU_R_709_2
        comp.colorTransferFunction = AVVideoTransferFunction_ITU_R_709_2
        comp.colorYCbCrMatrix = AVVideoYCbCrMatrix_ITU_R_709_2
        guard let ex = AVAssetExportSession(asset: asset, presetName: AVAssetExportPresetHighestQuality) else {
            print("no export session"); failed = true; sem.signal(); return
        }
        ex.videoComposition = comp
        try await ex.export(to: dst, as: .mov)
    } catch {
        print("export failed: \(error)"); failed = true
    }
    sem.signal()
}
sem.wait()
exit(failed ? 1 : 0)
