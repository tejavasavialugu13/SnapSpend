
import Foundation
import Vision
import ImageIO

func runOCR(imagePath: String) throws {
    let imageURL = URL(fileURLWithPath: imagePath)

    guard let imageSource = CGImageSourceCreateWithURL(
        imageURL as CFURL,
        nil
    ) else {
        throw NSError(
            domain: "SnapSpendOCR",
            code: 1,
            userInfo: [NSLocalizedDescriptionKey: "Cannot open image."]
        )
    }

    guard let image = CGImageSourceCreateImageAtIndex(
        imageSource,
        0,
        nil
    ) else {
        throw NSError(
            domain: "SnapSpendOCR",
            code: 2,
            userInfo: [NSLocalizedDescriptionKey: "Cannot read image."]
        )
    }

    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    request.recognitionLanguages = ["en-US"]

    let handler = VNImageRequestHandler(cgImage: image)
    try handler.perform([request])

    let observations = request.results ?? []

    for observation in observations {
        if let candidate = observation.topCandidates(1).first {
            print(candidate.string)
        }
    }
}

do {
    guard CommandLine.arguments.count > 1 else {
        throw NSError(
            domain: "SnapSpendOCR",
            code: 3,
            userInfo: [
                NSLocalizedDescriptionKey: "Usage: swift vision_ocr.swift image_path"
            ]
        )
    }

    try runOCR(imagePath: CommandLine.arguments[1])
} catch {
    fputs("OCR Error: \(error.localizedDescription)\n", stderr)
    exit(1)
}
