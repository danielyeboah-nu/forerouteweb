// This file was generated from JSON Schema using quicktype, do not modify it directly.
// To parse the JSON, add this file to your project and do:
//
//   let difficultyRequest = try DifficultyRequest(json)
//   let difficultyResponse = try DifficultyResponse(json)

import Foundation

// MARK: - DifficultyRequest
struct DifficultyRequest {
    let destination: LngLat?
    /// Mock/QA only: select a deterministic fixture response
    let fixtureID: String?
    let origin: LngLat?
    let segments: [Segment]
    let source: RouteSource?
}

// MARK: - LngLat
struct LngLat {
    let lat, lng: Double
    let name: String?
}

// MARK: - Segment
struct Segment {
    let departure: Date?
    let distanceM: Double
    let end: LngLat?
    let eta: Date?
    let polyline: [[Double]]?
    let roadType: RoadType?
    let source: RouteSource?
    let start: LngLat?
    let weather: WeatherCondition?
}

enum RoadType: String {
    case arterial
    case bridge
    case highway
    case mountain
    case residential
    case tunnel
    case unknown
}

enum RouteSource: String {
    case mapbox
    case mapkit
    case other
}

// MARK: - WeatherCondition
struct WeatherCondition {
    let dewPoint, humidity, precipitationIntensity: Double
    let precipitationType: PrecipitationType
    let temperature, visibility, windSpeed: Double
}

enum PrecipitationType: String {
    case freezingRain
    case none
    case rain
    case sleet
    case snow
}

// MARK: - DifficultyResponse
struct DifficultyResponse {
    let mappingVersion: String
    let reason: Reason
    let stars: Double?
}

enum Reason: String {
    case modelUnavailable
    case ok
    case outOfCoverage
}
