// This file was generated from JSON Schema using quicktype, do not modify it directly.
// To parse the JSON, add this file to your project and do:
//
//   let difficultyRequest = try DifficultyRequest(json)
//   let difficultyResponse = try DifficultyResponse(json)
//   let difficultyError = try DifficultyError(json)

import Foundation

/// Source-agnostic POST /api/difficulty request (v1), aligned with ML contract §3 / §10.
// MARK: - DifficultyRequest
struct DifficultyRequest {
    /// Required trip departure time, ISO 8601 with offset (e.g. 2026-12-18T10:00:00-05:00).
    let departureTime: Date
    let destination: LngLat?
    /// Mock/QA only: select a deterministic fixture response
    let fixtureID: String?
    let origin: LngLat?
    let segments: [Segment]
    /// Router metadata only (mapbox | mapkit). Not used for scoring.
    let source: RouteSource?
}

/// Optional midpoint when using start/end geometry
// MARK: - LngLat
struct LngLat {
    let lat: Double
    let lng: Double
    let name: String?
}

// MARK: - Segment
struct Segment {
    /// Segment length in meters (client geometry). Server resamples to ~1000 m for features.
    let distanceM: Double?
    let end: LngLat?
    /// Optional per-segment ETA, ISO 8601 with offset
    let eta: Date?
    /// Optional midpoint when using start/end geometry
    let midpoint: LngLat?
    /// WGS84 positions as [lng, lat] pairs
    let polyline: [[Double]]?
    let roadType: RoadType?
    let start: LngLat?
    let weather: ClientWeather?
}

/// Accepted on the wire but ignored in v1; server looks up road type (§3.3).
enum RoadType: String {
    case arterial
    case bridge
    case highway
    case residential
    case tunnel
}

/// Optional client weather in ML contract §3 units. Server fills or overrides missing fields.
// MARK: - ClientWeather
struct ClientWeather {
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
}

enum PrecipitationType: String {
    case freezingRain
    case none
    case rain
    case sleet
    case snow
}

/// Router metadata only (mapbox | mapkit). Not used for scoring.
enum RouteSource: String {
    case mapbox
    case mapkit
}

/// POST /api/difficulty success body (v1). stars is null exactly when reason != ok.
/// coverage_fraction is always required. A route is rated only when coverage_fraction >= 0.8
/// (owner decision); otherwise reason=out_of_coverage and stars=null. Mapping version is
/// folded into thresholds_version. No per-segment stars.
// MARK: - DifficultyResponse
struct DifficultyResponse {
    /// Fraction of route length in coverage. Must be >= 0.8 when reason=ok.
    ///
    /// Required even when out of coverage. Values below 0.8 fail the coverage rule.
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
}

enum Reason: String {
    case modelUnavailable
    case ok
    case outOfCoverage
}

/// 4xx body for invalid geometry or malformed requests. These are not reason codes.
// MARK: - DifficultyError
struct DifficultyError {
    let details: [String]?
    let error: Error
    let message: String
}

enum Error: String {
    case invalidGeometry
    case invalidRequest
    case unknownFixtureID
}
