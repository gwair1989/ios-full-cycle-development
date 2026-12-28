// Local Vision bridge for design_geometry.py. Only the parent process reads
// stdout. Keep one slot per input, including images Vision could not process.
import Foundation
import Vision

struct Line: Encodable {
    let text: String
    let confidence: Float
    let rect: [Double]
}

func recognize(_ path: String) throws -> [Line] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    request.minimumTextHeight = 0.005
    if #available(macOS 13.0, *) {
        request.automaticallyDetectsLanguage = true
    }
    try VNImageRequestHandler(url: URL(fileURLWithPath: path), options: [:]).perform([request])
    return (request.results ?? []).compactMap { observation in
        guard let candidate = observation.topCandidates(1).first else { return nil }
        let box = observation.boundingBox
        // Vision uses a bottom-left origin. The caller measures from the top.
        return Line(text: candidate.string, confidence: candidate.confidence,
                    rect: [box.minX, 1 - box.maxY, box.width, box.height])
    }
}

let results = CommandLine.arguments.dropFirst().map { path in
    autoreleasepool { try? recognize(path) }
}
FileHandle.standardOutput.write(try JSONEncoder().encode(results))
