import Foundation

func examplesRoot() -> URL {
    // #filePath = .../swift-roundtrip/Sources/main.swift
    URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent() // .../Sources
        .deletingLastPathComponent() // .../swift-roundtrip
        .deletingLastPathComponent() // .../difficulty
        .appendingPathComponent("examples")
}

func loadExample(_ relative: String) throws -> Data {
    let url = examplesRoot().appendingPathComponent(relative)
    return try Data(contentsOf: url)
}

func assert(_ condition: @autoclosure () -> Bool, _ message: String) {
    if !condition() {
        fputs("FAIL: \(message)\n", stderr)
        exit(1)
    }
}

func jsonObject(_ data: Data) throws -> [String: Any] {
    let obj = try JSONSerialization.jsonObject(with: data)
    guard let dict = obj as? [String: Any] else {
        throw NSError(domain: "DifficultyRoundtrip", code: 1, userInfo: [
            NSLocalizedDescriptionKey: "expected JSON object",
        ])
    }
    return dict
}

func listValidResponses() throws -> [String] {
    let dir = examplesRoot().appendingPathComponent("valid")
    let names = try FileManager.default.contentsOfDirectory(atPath: dir.path)
    return names.filter { $0.hasPrefix("response-") && $0.hasSuffix(".json") }.sorted()
}

// At least one valid request: field names stay snake_case on the wire.
do {
    let raw = try loadExample("valid/request-boston-polyline.json")
    let decoded = try DifficultyRequest(data: raw)
    assert(decoded.source == .mapbox, "request source enum")
    let encoded = try decoded.jsonData()
    let wire = try jsonObject(encoded)
    assert(wire["departure_time"] != nil, "request keeps departure_time key")
    assert(wire["segments"] is [Any], "segments present")
    if let source = wire["source"] as? String {
        assert(source == "mapbox", "source raw value mapbox")
    }
    print("ok request round-trip")
}

// Decode every valid response-*.json, re-encode, assert snake_case + enum raw values.
let responses = try listValidResponses()
assert(!responses.isEmpty, "expected valid/response-*.json fixtures")
for name in responses {
    let raw = try loadExample("valid/\(name)")
    let decoded = try DifficultyResponse(data: raw)
    let encoded = try decoded.jsonData()
    let wire = try jsonObject(encoded)

    assert(wire["coverage_fraction"] != nil, "\(name): coverage_fraction key")
    assert(wire["thresholds_version"] != nil, "\(name): thresholds_version key")
    assert(wire["model_version"] != nil, "\(name): model_version key")
    assert(wire["reason"] is String, "\(name): reason string")

    let reason = wire["reason"] as! String
    switch decoded.reason {
    case .ok:
        assert(reason == "ok", "\(name): reason raw ok")
        assert(decoded.stars != nil, "\(name): stars present when ok")
    case .outOfCoverage:
        assert(reason == "out_of_coverage", "\(name): reason raw out_of_coverage")
        assert(decoded.stars == nil, "\(name): stars null when out_of_coverage")
    case .modelUnavailable:
        assert(reason == "model_unavailable", "\(name): reason raw model_unavailable")
        assert(decoded.stars == nil, "\(name): stars null when model_unavailable")
    }

    print("ok response \(name)")
}

// Explicit out_of_coverage snake_case check.
do {
    let raw = try loadExample("valid/response-out-of-coverage.json")
    let decoded = try DifficultyResponse(data: raw)
    assert(decoded.reason == .outOfCoverage, "out_of_coverage enum case")
    let wire = try jsonObject(try decoded.jsonData())
    assert(wire["reason"] as? String == "out_of_coverage", "reason raw value out_of_coverage")
    print("ok out_of_coverage raw value")
}

print("Swift difficulty contract round-trip passed (\(responses.count) responses)")
