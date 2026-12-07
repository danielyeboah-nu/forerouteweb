import Foundation

func loadExample(_ relative: String) throws -> Data {
    let root = URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent() // Sources
        .deletingLastPathComponent() // swift-roundtrip
        .deletingLastPathComponent() // difficulty
    let url = root.appendingPathComponent("examples").appendingPathComponent(relative)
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

// Request round-trip: field names stay snake_case on the wire.
do {
    let raw = try loadExample("valid/request-boston-polyline.json")
    let decoded = try DifficultyRequest(data: raw)
    assert(decoded.source == .mapbox, "request source enum")
    let encoded = try decoded.jsonData()
    let wire = try jsonObject(encoded)
    assert(wire["departure_time"] != nil, "request keeps departure_time key")
    assert(wire["fixture_id"] == nil || wire["fixture_id"] is String || wire["fixture_id"] is NSNull, "fixture_id key shape")
    assert(wire["segments"] is [Any], "segments present")
    print("ok request round-trip")
}

// Response ok round-trip.
do {
    let raw = try loadExample("valid/response-stars-3-5.json")
    let decoded = try DifficultyResponse(data: raw)
    assert(decoded.reason == .ok, "stars-3.5 reason")
    assert(decoded.stars == 3.5, "stars-3.5 value")
    let encoded = try decoded.jsonData()
    let wire = try jsonObject(encoded)
    assert(wire["coverage_fraction"] != nil, "coverage_fraction key")
    assert(wire["thresholds_version"] != nil, "thresholds_version key")
    assert(wire["model_version"] != nil, "model_version key")
    assert(wire["reason"] as? String == "ok", "reason wire value")
    print("ok response stars-3.5 round-trip")
}

// out_of_coverage: enum raw value must be snake_case on the wire.
do {
    let raw = try loadExample("valid/response-out-of-coverage.json")
    let decoded = try DifficultyResponse(data: raw)
    assert(decoded.reason == .outOfCoverage, "out_of_coverage enum case")
    assert(decoded.stars == nil, "stars null when out_of_coverage")
    let encoded = try decoded.jsonData()
    let wire = try jsonObject(encoded)
    assert(wire["reason"] as? String == "out_of_coverage", "reason raw value out_of_coverage")
    assert(wire["coverage_fraction"] != nil, "coverage_fraction required")
    print("ok response out_of_coverage round-trip")
}

print("Swift difficulty contract round-trip passed")
