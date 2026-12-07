// This file was generated from JSON Schema using quicktype, do not modify it directly.
// To parse the JSON, add this file to your project and do:
//
//   let difficultyRequest = try DifficultyRequest(json)
//   let difficultyResponse = try DifficultyResponse(json)
//   let difficultyError = try DifficultyError(json)

import Foundation

/// Source-agnostic POST /api/difficulty request (v1), aligned with ML contract §3 / §10.
// MARK: - DifficultyRequest
struct DifficultyRequest: Codable {
    /// Required trip departure time, ISO 8601 with offset (e.g. 2026-12-18T10:00:00-05:00).
    /// hour_of_day, day_of_week and month are derived from departure_time (or segment eta)
    /// converted to America/New_York local time, regardless of the offset sent.
    let departureTime: Date
    let destination: LngLat?
    /// Mock/QA only: select a deterministic fixture response
    let fixtureID: String?
    let origin: LngLat?
    let segments: [Segment]
    /// Router metadata only (mapbox | mapkit). Not used for scoring.
    let source: RouteSource?

    enum CodingKeys: String, CodingKey {
        case departureTime = "departure_time"
        case destination
        case fixtureID = "fixture_id"
        case origin, segments, source
    }
}

// MARK: DifficultyRequest convenience initializers and mutators

extension DifficultyRequest {
    init(data: Data) throws {
        self = try newJSONDecoder().decode(DifficultyRequest.self, from: data)
    }

    init(_ json: String, using encoding: String.Encoding = .utf8) throws {
        guard let data = json.data(using: encoding) else {
            throw NSError(domain: "JSONDecoding", code: 0, userInfo: nil)
        }
        try self.init(data: data)
    }

    init(fromURL url: URL) throws {
        try self.init(data: try Data(contentsOf: url))
    }

    func with(
        departureTime: Date? = nil,
        destination: LngLat?? = nil,
        fixtureID: String?? = nil,
        origin: LngLat?? = nil,
        segments: [Segment]? = nil,
        source: RouteSource?? = nil
    ) -> DifficultyRequest {
        return DifficultyRequest(
            departureTime: departureTime ?? self.departureTime,
            destination: destination ?? self.destination,
            fixtureID: fixtureID ?? self.fixtureID,
            origin: origin ?? self.origin,
            segments: segments ?? self.segments,
            source: source ?? self.source
        )
    }

    func jsonData() throws -> Data {
        return try newJSONEncoder().encode(self)
    }

    func jsonString(encoding: String.Encoding = .utf8) throws -> String? {
        return String(data: try self.jsonData(), encoding: encoding)
    }
}

/// Optional midpoint when using start/end geometry
// MARK: - LngLat
struct LngLat: Codable {
    let lat: Double
    let lng: Double
    let name: String?
}

// MARK: LngLat convenience initializers and mutators

extension LngLat {
    init(data: Data) throws {
        self = try newJSONDecoder().decode(LngLat.self, from: data)
    }

    init(_ json: String, using encoding: String.Encoding = .utf8) throws {
        guard let data = json.data(using: encoding) else {
            throw NSError(domain: "JSONDecoding", code: 0, userInfo: nil)
        }
        try self.init(data: data)
    }

    init(fromURL url: URL) throws {
        try self.init(data: try Data(contentsOf: url))
    }

    func with(
        lat: Double? = nil,
        lng: Double? = nil,
        name: String?? = nil
    ) -> LngLat {
        return LngLat(
            lat: lat ?? self.lat,
            lng: lng ?? self.lng,
            name: name ?? self.name
        )
    }

    func jsonData() throws -> Data {
        return try newJSONEncoder().encode(self)
    }

    func jsonString(encoding: String.Encoding = .utf8) throws -> String? {
        return String(data: try self.jsonData(), encoding: encoding)
    }
}

// MARK: - Segment
struct Segment: Codable {
    /// Segment length in meters (client geometry). Server resamples to ~1000 m for features.
    let distanceM: Double?
    let end: LngLat?
    /// Optional per-segment ETA, ISO 8601 with offset. When present, hour_of_day / day_of_week /
    /// month for that segment are derived from this instant in America/New_York local time,
    /// regardless of the offset sent.
    let eta: Date?
    /// Optional midpoint when using start/end geometry
    let midpoint: LngLat?
    /// WGS84 positions as [lng, lat] pairs
    let polyline: [[Double]]?
    let roadType: RoadType?
    let start: LngLat?
    let weather: ClientWeather?

    enum CodingKeys: String, CodingKey {
        case distanceM = "distance_m"
        case end, eta, midpoint, polyline
        case roadType = "road_type"
        case start, weather
    }
}

// MARK: Segment convenience initializers and mutators

extension Segment {
    init(data: Data) throws {
        self = try newJSONDecoder().decode(Segment.self, from: data)
    }

    init(_ json: String, using encoding: String.Encoding = .utf8) throws {
        guard let data = json.data(using: encoding) else {
            throw NSError(domain: "JSONDecoding", code: 0, userInfo: nil)
        }
        try self.init(data: data)
    }

    init(fromURL url: URL) throws {
        try self.init(data: try Data(contentsOf: url))
    }

    func with(
        distanceM: Double?? = nil,
        end: LngLat?? = nil,
        eta: Date?? = nil,
        midpoint: LngLat?? = nil,
        polyline: [[Double]]?? = nil,
        roadType: RoadType?? = nil,
        start: LngLat?? = nil,
        weather: ClientWeather?? = nil
    ) -> Segment {
        return Segment(
            distanceM: distanceM ?? self.distanceM,
            end: end ?? self.end,
            eta: eta ?? self.eta,
            midpoint: midpoint ?? self.midpoint,
            polyline: polyline ?? self.polyline,
            roadType: roadType ?? self.roadType,
            start: start ?? self.start,
            weather: weather ?? self.weather
        )
    }

    func jsonData() throws -> Data {
        return try newJSONEncoder().encode(self)
    }

    func jsonString(encoding: String.Encoding = .utf8) throws -> String? {
        return String(data: try self.jsonData(), encoding: encoding)
    }
}

/// Accepted on the wire but ignored in v1; server looks up road type (§3.3).
enum RoadType: String, Codable {
    case arterial = "arterial"
    case bridge = "bridge"
    case highway = "highway"
    case residential = "residential"
    case tunnel = "tunnel"
}

/// Optional client weather in ML contract §3 units. Server fills or overrides missing fields.
// MARK: - ClientWeather
struct ClientWeather: Codable {
    /// °C
    let dewPoint: Double?
    /// percent 0-100
    let humidity: Double?
    /// mm/h liquid water equivalent, all types
    let precipitationIntensity: Double?
    let precipitationType: PrecipitationType?
    /// °C
    let temperature: Double?
    /// km; missing → 10 at serve time
    let visibility: Double?
    /// km/h
    let windSpeed: Double?

    enum CodingKeys: String, CodingKey {
        case dewPoint = "dew_point"
        case humidity
        case precipitationIntensity = "precipitation_intensity"
        case precipitationType = "precipitation_type"
        case temperature, visibility
        case windSpeed = "wind_speed"
    }
}

// MARK: ClientWeather convenience initializers and mutators

extension ClientWeather {
    init(data: Data) throws {
        self = try newJSONDecoder().decode(ClientWeather.self, from: data)
    }

    init(_ json: String, using encoding: String.Encoding = .utf8) throws {
        guard let data = json.data(using: encoding) else {
            throw NSError(domain: "JSONDecoding", code: 0, userInfo: nil)
        }
        try self.init(data: data)
    }

    init(fromURL url: URL) throws {
        try self.init(data: try Data(contentsOf: url))
    }

    func with(
        dewPoint: Double?? = nil,
        humidity: Double?? = nil,
        precipitationIntensity: Double?? = nil,
        precipitationType: PrecipitationType?? = nil,
        temperature: Double?? = nil,
        visibility: Double?? = nil,
        windSpeed: Double?? = nil
    ) -> ClientWeather {
        return ClientWeather(
            dewPoint: dewPoint ?? self.dewPoint,
            humidity: humidity ?? self.humidity,
            precipitationIntensity: precipitationIntensity ?? self.precipitationIntensity,
            precipitationType: precipitationType ?? self.precipitationType,
            temperature: temperature ?? self.temperature,
            visibility: visibility ?? self.visibility,
            windSpeed: windSpeed ?? self.windSpeed
        )
    }

    func jsonData() throws -> Data {
        return try newJSONEncoder().encode(self)
    }

    func jsonString(encoding: String.Encoding = .utf8) throws -> String? {
        return String(data: try self.jsonData(), encoding: encoding)
    }
}

enum PrecipitationType: String, Codable {
    case freezingRain = "freezingRain"
    case none = "none"
    case rain = "rain"
    case sleet = "sleet"
    case snow = "snow"
}

/// Router metadata only (mapbox | mapkit). Not used for scoring.
enum RouteSource: String, Codable {
    case mapbox = "mapbox"
    case mapkit = "mapkit"
}

/// POST /api/difficulty success body (v1). stars is null exactly when reason != ok.
/// coverage_fraction is always required. A route is rated only when coverage_fraction >= 0.8
/// (owner decision); otherwise reason=out_of_coverage and stars=null. Mapping version is
/// folded into thresholds_version. No per-segment stars.
// MARK: - DifficultyResponse
struct DifficultyResponse: Codable {
    /// Fraction of route length in coverage. Must be >= 0.8 when reason=ok.
    ///
    /// Required. Must be < 0.8 when reason=out_of_coverage (coverage rule threshold is 0.8).
    ///
    /// Required even when the model is unavailable
    let coverageFraction: Double
    let modelVersion: String
    /// Route-level model probability (debug)
    ///
    /// Null if the model did not run
    let probability: Double?
    let reason: Reason
    let stars: Double?
    /// Star-threshold artifact version. Also serves as the mapping version (no separate
    /// mapping_version field).
    let thresholdsVersion: String

    enum CodingKeys: String, CodingKey {
        case coverageFraction = "coverage_fraction"
        case modelVersion = "model_version"
        case probability, reason, stars
        case thresholdsVersion = "thresholds_version"
    }
}

// MARK: DifficultyResponse convenience initializers and mutators

extension DifficultyResponse {
    init(data: Data) throws {
        self = try newJSONDecoder().decode(DifficultyResponse.self, from: data)
    }

    init(_ json: String, using encoding: String.Encoding = .utf8) throws {
        guard let data = json.data(using: encoding) else {
            throw NSError(domain: "JSONDecoding", code: 0, userInfo: nil)
        }
        try self.init(data: data)
    }

    init(fromURL url: URL) throws {
        try self.init(data: try Data(contentsOf: url))
    }

    func with(
        coverageFraction: Double? = nil,
        modelVersion: String? = nil,
        probability: Double?? = nil,
        reason: Reason? = nil,
        stars: Double?? = nil,
        thresholdsVersion: String? = nil
    ) -> DifficultyResponse {
        return DifficultyResponse(
            coverageFraction: coverageFraction ?? self.coverageFraction,
            modelVersion: modelVersion ?? self.modelVersion,
            probability: probability ?? self.probability,
            reason: reason ?? self.reason,
            stars: stars ?? self.stars,
            thresholdsVersion: thresholdsVersion ?? self.thresholdsVersion
        )
    }

    func jsonData() throws -> Data {
        return try newJSONEncoder().encode(self)
    }

    func jsonString(encoding: String.Encoding = .utf8) throws -> String? {
        return String(data: try self.jsonData(), encoding: encoding)
    }
}

enum Reason: String, Codable {
    case modelUnavailable = "model_unavailable"
    case ok = "ok"
    case outOfCoverage = "out_of_coverage"
}

/// 4xx body for invalid geometry or malformed requests. These are not reason codes.
// MARK: - DifficultyError
struct DifficultyError: Codable {
    let details: [String]?
    let error: DifficultyErrorCode
    let message: String
}

// MARK: DifficultyError convenience initializers and mutators

extension DifficultyError {
    init(data: Data) throws {
        self = try newJSONDecoder().decode(DifficultyError.self, from: data)
    }

    init(_ json: String, using encoding: String.Encoding = .utf8) throws {
        guard let data = json.data(using: encoding) else {
            throw NSError(domain: "JSONDecoding", code: 0, userInfo: nil)
        }
        try self.init(data: data)
    }

    init(fromURL url: URL) throws {
        try self.init(data: try Data(contentsOf: url))
    }

    func with(
        details: [String]?? = nil,
        error: DifficultyErrorCode? = nil,
        message: String? = nil
    ) -> DifficultyError {
        return DifficultyError(
            details: details ?? self.details,
            error: error ?? self.error,
            message: message ?? self.message
        )
    }

    func jsonData() throws -> Data {
        return try newJSONEncoder().encode(self)
    }

    func jsonString(encoding: String.Encoding = .utf8) throws -> String? {
        return String(data: try self.jsonData(), encoding: encoding)
    }
}

enum DifficultyErrorCode: String, Codable {
    case invalidGeometry = "invalid_geometry"
    case invalidRequest = "invalid_request"
    case unknownFixtureID = "unknown_fixture_id"
}

// MARK: - Helper functions for creating encoders and decoders

func newJSONDecoder() -> JSONDecoder {
    let decoder = JSONDecoder()
    if #available(iOS 10.0, OSX 10.12, tvOS 10.0, watchOS 3.0, *) {
        decoder.dateDecodingStrategy = .iso8601
    }
    return decoder
}

func newJSONEncoder() -> JSONEncoder {
    let encoder = JSONEncoder()
    if #available(iOS 10.0, OSX 10.12, tvOS 10.0, watchOS 3.0, *) {
        encoder.dateEncodingStrategy = .iso8601
    }
    return encoder
}
