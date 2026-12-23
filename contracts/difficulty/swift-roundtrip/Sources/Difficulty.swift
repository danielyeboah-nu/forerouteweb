// This file was generated from JSON Schema using quicktype, do not modify it directly.
// To parse the JSON, add this file to your project and do:
//
//   let difficultyRequest = try DifficultyRequest(json)
//   let difficultyResponse = try DifficultyResponse(json)
//   let difficultyError = try DifficultyError(json)

import Foundation

/// Source-agnostic POST /api/difficulty request (v1), aligned with ML contract §3 / §10.
// MARK: - DifficultyRequest
public struct DifficultyRequest: Codable {
    /// Required trip departure time, ISO 8601 with offset (e.g. 2026-12-18T10:00:00-05:00).
    /// hour_of_day, day_of_week and month are derived from departure_time (or segment eta)
    /// converted to America/New_York local time, regardless of the offset sent.
    public let departureTime: Date
    public let destination: LngLat?
    /// Mock/QA only: select a deterministic fixture response
    public let fixtureID: String?
    public let origin: LngLat?
    public let segments: [Segment]
    /// Router metadata only (mapbox | mapkit). Not used for scoring.
    public let source: RouteSource?

    public enum CodingKeys: String, CodingKey {
        case departureTime = "departure_time"
        case destination
        case fixtureID = "fixture_id"
        case origin, segments, source
    }

    public init(departureTime: Date, destination: LngLat?, fixtureID: String?, origin: LngLat?, segments: [Segment], source: RouteSource?) {
        self.departureTime = departureTime
        self.destination = destination
        self.fixtureID = fixtureID
        self.origin = origin
        self.segments = segments
        self.source = source
    }
}

// MARK: DifficultyRequest convenience initializers and mutators

public extension DifficultyRequest {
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
public struct LngLat: Codable {
    public let lat: Double
    public let lng: Double
    public let name: String?

    public init(lat: Double, lng: Double, name: String?) {
        self.lat = lat
        self.lng = lng
        self.name = name
    }
}

// MARK: LngLat convenience initializers and mutators

public extension LngLat {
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
public struct Segment: Codable {
    /// Segment length in meters (client geometry). Server resamples to ~1000 m for features.
    public let distanceM: Double?
    public let end: LngLat?
    /// Optional per-segment ETA, ISO 8601 with offset. When present, hour_of_day / day_of_week /
    /// month for that segment are derived from this instant in America/New_York local time,
    /// regardless of the offset sent.
    public let eta: Date?
    /// Optional midpoint when using start/end geometry
    public let midpoint: LngLat?
    /// WGS84 positions as [lng, lat] pairs
    public let polyline: [[Double]]?
    public let roadType: RoadType?
    public let start: LngLat?
    public let weather: ClientWeather?

    public enum CodingKeys: String, CodingKey {
        case distanceM = "distance_m"
        case end, eta, midpoint, polyline
        case roadType = "road_type"
        case start, weather
    }

    public init(distanceM: Double?, end: LngLat?, eta: Date?, midpoint: LngLat?, polyline: [[Double]]?, roadType: RoadType?, start: LngLat?, weather: ClientWeather?) {
        self.distanceM = distanceM
        self.end = end
        self.eta = eta
        self.midpoint = midpoint
        self.polyline = polyline
        self.roadType = roadType
        self.start = start
        self.weather = weather
    }
}

// MARK: Segment convenience initializers and mutators

public extension Segment {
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
public enum RoadType: String, Codable {
    case arterial = "arterial"
    case bridge = "bridge"
    case highway = "highway"
    case residential = "residential"
    case tunnel = "tunnel"
}

/// Optional client weather in ML contract §3 units. Server fills or overrides missing fields.
// MARK: - ClientWeather
public struct ClientWeather: Codable {
    /// °C
    public let dewPoint: Double?
    /// percent 0-100
    public let humidity: Double?
    /// mm/h liquid water equivalent, all types
    public let precipitationIntensity: Double?
    public let precipitationType: PrecipitationType?
    /// °C
    public let temperature: Double?
    /// km; missing → 10 at serve time
    public let visibility: Double?
    /// km/h
    public let windSpeed: Double?

    public enum CodingKeys: String, CodingKey {
        case dewPoint = "dew_point"
        case humidity
        case precipitationIntensity = "precipitation_intensity"
        case precipitationType = "precipitation_type"
        case temperature, visibility
        case windSpeed = "wind_speed"
    }

    public init(dewPoint: Double?, humidity: Double?, precipitationIntensity: Double?, precipitationType: PrecipitationType?, temperature: Double?, visibility: Double?, windSpeed: Double?) {
        self.dewPoint = dewPoint
        self.humidity = humidity
        self.precipitationIntensity = precipitationIntensity
        self.precipitationType = precipitationType
        self.temperature = temperature
        self.visibility = visibility
        self.windSpeed = windSpeed
    }
}

// MARK: ClientWeather convenience initializers and mutators

public extension ClientWeather {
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

public enum PrecipitationType: String, Codable {
    case freezingRain = "freezingRain"
    case none = "none"
    case rain = "rain"
    case sleet = "sleet"
    case snow = "snow"
}

/// Router metadata only (mapbox | mapkit). Not used for scoring.
public enum RouteSource: String, Codable {
    case mapbox = "mapbox"
    case mapkit = "mapkit"
}

/// POST /api/difficulty success body (v1). stars is null exactly when reason != ok.
/// coverage_fraction is always required. A route is rated only when coverage_fraction >= 0.8
/// (owner decision); otherwise reason=out_of_coverage and stars=null. Star direction is
/// higher_stars_safer (5★ safest/easiest → 1★ riskiest/hardest). Mapping version is folded
/// into thresholds_version. No per-segment stars. Optional factors (ok only) and
/// crash_history (any reason) are additive; clients with additionalProperties:false must
/// accept them when present and remain compatible when omitted.
// MARK: - DifficultyResponse
public struct DifficultyResponse: Codable {
    /// Fraction of route length in coverage. Must be >= 0.8 when reason=ok.
    ///
    /// Required. Must be < 0.8 when reason=out_of_coverage (coverage rule threshold is 0.8).
    ///
    /// Required even when the model is unavailable
    public let coverageFraction: Double
    public let crashHistory: CrashHistory?
    /// Optional short factor labels when reason=ok. Omitted when reason != ok.
    public let factors: [String]?
    public let modelVersion: String
    /// Route-level model risk probability (debug). Under higher_stars_safer, higher probability
    /// maps to fewer stars.
    ///
    /// Null if the model did not run
    public let probability: Double?
    public let reason: Reason
    public let stars: Double?
    /// Star-threshold artifact version. Also serves as the mapping version (no separate
    /// mapping_version field).
    public let thresholdsVersion: String

    public enum CodingKeys: String, CodingKey {
        case coverageFraction = "coverage_fraction"
        case crashHistory = "crash_history"
        case factors
        case modelVersion = "model_version"
        case probability, reason, stars
        case thresholdsVersion = "thresholds_version"
    }

    public init(coverageFraction: Double, crashHistory: CrashHistory?, factors: [String]?, modelVersion: String, probability: Double?, reason: Reason, stars: Double?, thresholdsVersion: String) {
        self.coverageFraction = coverageFraction
        self.crashHistory = crashHistory
        self.factors = factors
        self.modelVersion = modelVersion
        self.probability = probability
        self.reason = reason
        self.stars = stars
        self.thresholdsVersion = thresholdsVersion
    }
}

// MARK: DifficultyResponse convenience initializers and mutators

public extension DifficultyResponse {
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
        crashHistory: CrashHistory?? = nil,
        factors: [String]?? = nil,
        modelVersion: String? = nil,
        probability: Double?? = nil,
        reason: Reason? = nil,
        stars: Double?? = nil,
        thresholdsVersion: String? = nil
    ) -> DifficultyResponse {
        return DifficultyResponse(
            coverageFraction: coverageFraction ?? self.coverageFraction,
            crashHistory: crashHistory ?? self.crashHistory,
            factors: factors ?? self.factors,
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

// MARK: - CrashHistory
public struct CrashHistory: Codable {
    public let coverage: Coverage?
    public let indexVersion: String?
    public let outsideNewEngland: Bool?
    public let status: Status
    public let stretches: [CrashHistoryStretch]?
    public let stretchesFound: Int?
    public let uncoveredStates: [String]?

    public enum CodingKeys: String, CodingKey {
        case coverage
        case indexVersion = "index_version"
        case outsideNewEngland = "outside_new_england"
        case status, stretches
        case stretchesFound = "stretches_found"
        case uncoveredStates = "uncovered_states"
    }

    public init(coverage: Coverage?, indexVersion: String?, outsideNewEngland: Bool?, status: Status, stretches: [CrashHistoryStretch]?, stretchesFound: Int?, uncoveredStates: [String]?) {
        self.coverage = coverage
        self.indexVersion = indexVersion
        self.outsideNewEngland = outsideNewEngland
        self.status = status
        self.stretches = stretches
        self.stretchesFound = stretchesFound
        self.uncoveredStates = uncoveredStates
    }
}

// MARK: CrashHistory convenience initializers and mutators

public extension CrashHistory {
    init(data: Data) throws {
        self = try newJSONDecoder().decode(CrashHistory.self, from: data)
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
        coverage: Coverage?? = nil,
        indexVersion: String?? = nil,
        outsideNewEngland: Bool?? = nil,
        status: Status? = nil,
        stretches: [CrashHistoryStretch]?? = nil,
        stretchesFound: Int?? = nil,
        uncoveredStates: [String]?? = nil
    ) -> CrashHistory {
        return CrashHistory(
            coverage: coverage ?? self.coverage,
            indexVersion: indexVersion ?? self.indexVersion,
            outsideNewEngland: outsideNewEngland ?? self.outsideNewEngland,
            status: status ?? self.status,
            stretches: stretches ?? self.stretches,
            stretchesFound: stretchesFound ?? self.stretchesFound,
            uncoveredStates: uncoveredStates ?? self.uncoveredStates
        )
    }

    func jsonData() throws -> Data {
        return try newJSONEncoder().encode(self)
    }

    func jsonString(encoding: String.Encoding = .utf8) throws -> String? {
        return String(data: try self.jsonData(), encoding: encoding)
    }
}

public enum Coverage: String, Codable {
    case full = "full"
    case partial = "partial"
}

public enum Status: String, Codable {
    case ok = "ok"
    case unavailable = "unavailable"
}

// MARK: - CrashHistoryStretch
public struct CrashHistoryStretch: Codable {
    public let endDistanceM, endDistanceMi: Double
    public let geometry: [[Double]]
    public let label: String?
    public let lengthMi, peakCrashesPerKM: Double
    public let recordedCrashes: Int
    public let severity, startDistanceM, startDistanceMi: Double
    public let states: [String]

    public enum CodingKeys: String, CodingKey {
        case endDistanceM = "end_distance_m"
        case endDistanceMi = "end_distance_mi"
        case geometry, label
        case lengthMi = "length_mi"
        case peakCrashesPerKM = "peak_crashes_per_km"
        case recordedCrashes = "recorded_crashes"
        case severity
        case startDistanceM = "start_distance_m"
        case startDistanceMi = "start_distance_mi"
        case states
    }

    public init(endDistanceM: Double, endDistanceMi: Double, geometry: [[Double]], label: String?, lengthMi: Double, peakCrashesPerKM: Double, recordedCrashes: Int, severity: Double, startDistanceM: Double, startDistanceMi: Double, states: [String]) {
        self.endDistanceM = endDistanceM
        self.endDistanceMi = endDistanceMi
        self.geometry = geometry
        self.label = label
        self.lengthMi = lengthMi
        self.peakCrashesPerKM = peakCrashesPerKM
        self.recordedCrashes = recordedCrashes
        self.severity = severity
        self.startDistanceM = startDistanceM
        self.startDistanceMi = startDistanceMi
        self.states = states
    }
}

// MARK: CrashHistoryStretch convenience initializers and mutators

public extension CrashHistoryStretch {
    init(data: Data) throws {
        self = try newJSONDecoder().decode(CrashHistoryStretch.self, from: data)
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
        endDistanceM: Double? = nil,
        endDistanceMi: Double? = nil,
        geometry: [[Double]]? = nil,
        label: String?? = nil,
        lengthMi: Double? = nil,
        peakCrashesPerKM: Double? = nil,
        recordedCrashes: Int? = nil,
        severity: Double? = nil,
        startDistanceM: Double? = nil,
        startDistanceMi: Double? = nil,
        states: [String]? = nil
    ) -> CrashHistoryStretch {
        return CrashHistoryStretch(
            endDistanceM: endDistanceM ?? self.endDistanceM,
            endDistanceMi: endDistanceMi ?? self.endDistanceMi,
            geometry: geometry ?? self.geometry,
            label: label ?? self.label,
            lengthMi: lengthMi ?? self.lengthMi,
            peakCrashesPerKM: peakCrashesPerKM ?? self.peakCrashesPerKM,
            recordedCrashes: recordedCrashes ?? self.recordedCrashes,
            severity: severity ?? self.severity,
            startDistanceM: startDistanceM ?? self.startDistanceM,
            startDistanceMi: startDistanceMi ?? self.startDistanceMi,
            states: states ?? self.states
        )
    }

    func jsonData() throws -> Data {
        return try newJSONEncoder().encode(self)
    }

    func jsonString(encoding: String.Encoding = .utf8) throws -> String? {
        return String(data: try self.jsonData(), encoding: encoding)
    }
}

public enum Reason: String, Codable {
    case modelUnavailable = "model_unavailable"
    case ok = "ok"
    case outOfCoverage = "out_of_coverage"
}

/// Error body for invalid geometry, malformed requests, unknown fixtures, or mock model
/// failures. These are not reason codes.
// MARK: - DifficultyError
public struct DifficultyError: Codable {
    public let details: [String]?
    public let error: DifficultyErrorCode
    public let message: String

    public init(details: [String]?, error: DifficultyErrorCode, message: String) {
        self.details = details
        self.error = error
        self.message = message
    }
}

// MARK: DifficultyError convenience initializers and mutators

public extension DifficultyError {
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

public enum DifficultyErrorCode: String, Codable {
    case invalidGeometry = "invalid_geometry"
    case invalidRequest = "invalid_request"
    case modelError = "model_error"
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
