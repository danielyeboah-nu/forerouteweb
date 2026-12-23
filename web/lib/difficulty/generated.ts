/**
 * Source-agnostic POST /api/difficulty request (v1), aligned with ML contract §3 / §10.
 */
export interface DifficultyRequest {
    /**
     * Required trip departure time, ISO 8601 with offset (e.g. 2026-12-18T10:00:00-05:00).
     * hour_of_day, day_of_week and month are derived from departure_time (or segment eta)
     * converted to America/New_York local time, regardless of the offset sent.
     */
    departure_time: string;
    destination?:   LngLat;
    /**
     * Mock/QA only: select a deterministic fixture response
     */
    fixture_id?: string;
    origin?:     LngLat;
    segments:    Segment[];
    /**
     * Router metadata only (mapbox | mapkit). Not used for scoring.
     */
    source?: RouteSource;
}

/**
 * Optional midpoint when using start/end geometry
 */
export interface LngLat {
    lat:   number;
    lng:   number;
    name?: string;
}

export interface Segment {
    /**
     * Segment length in meters (client geometry). Server resamples to ~1000 m for features.
     */
    distance_m?: number;
    end?:        LngLat;
    /**
     * Optional per-segment ETA, ISO 8601 with offset. When present, hour_of_day / day_of_week /
     * month for that segment are derived from this instant in America/New_York local time,
     * regardless of the offset sent.
     */
    eta?: string;
    /**
     * Optional midpoint when using start/end geometry
     */
    midpoint?: LngLat;
    /**
     * WGS84 positions as [lng, lat] pairs
     */
    polyline?:  Array<number[]>;
    road_type?: RoadType;
    start?:     LngLat;
    weather?:   ClientWeather;
}

/**
 * Accepted on the wire but ignored in v1; server looks up road type (§3.3).
 */
export enum RoadType {
    Arterial = "arterial",
    Bridge = "bridge",
    Highway = "highway",
    Residential = "residential",
    Tunnel = "tunnel",
}

/**
 * Optional client weather in ML contract §3 units. Server fills or overrides missing fields.
 */
export interface ClientWeather {
    /**
     * °C
     */
    dew_point?: number;
    /**
     * percent 0-100
     */
    humidity?: number;
    /**
     * mm/h liquid water equivalent, all types
     */
    precipitation_intensity?: number;
    precipitation_type?:      PrecipitationType;
    /**
     * °C
     */
    temperature?: number;
    /**
     * km; missing → 10 at serve time
     */
    visibility?: number;
    /**
     * km/h
     */
    wind_speed?: number;
}

export enum PrecipitationType {
    FreezingRain = "freezingRain",
    None = "none",
    Rain = "rain",
    Sleet = "sleet",
    Snow = "snow",
}

/**
 * Router metadata only (mapbox | mapkit). Not used for scoring.
 */
export enum RouteSource {
    Mapbox = "mapbox",
    Mapkit = "mapkit",
}

/**
 * POST /api/difficulty success body (v1). stars is null exactly when reason != ok.
 * coverage_fraction is always required. A route is rated only when coverage_fraction >= 0.8
 * (owner decision); otherwise reason=out_of_coverage and stars=null. Star direction is
 * higher_stars_safer (5★ safest/easiest → 1★ riskiest/hardest). Mapping version is folded
 * into thresholds_version. No per-segment stars. Optional factors (ok only) and
 * crash_history (any reason) are additive; clients with additionalProperties:false must
 * accept them when present and remain compatible when omitted.
 */
export interface DifficultyResponse {
    /**
     * Fraction of route length in coverage. Must be >= 0.8 when reason=ok.
     *
     * Required. Must be < 0.8 when reason=out_of_coverage (coverage rule threshold is 0.8).
     *
     * Required even when the model is unavailable
     */
    coverage_fraction: number;
    crash_history?:    CrashHistory;
    /**
     * Optional short factor labels when reason=ok. Omitted when reason != ok.
     */
    factors?:      string[];
    model_version: string;
    /**
     * Route-level model risk probability (debug). Under higher_stars_safer, higher probability
     * maps to fewer stars.
     *
     * Null if the model did not run
     */
    probability: number | null;
    reason:      Reason;
    stars:       number | null;
    /**
     * Star-threshold artifact version. Also serves as the mapping version (no separate
     * mapping_version field).
     */
    thresholds_version: string;
}

export interface CrashHistory {
    coverage?:            Coverage;
    index_version?:       string;
    outside_new_england?: boolean;
    status:               Status;
    stretches?:           CrashHistoryStretch[];
    stretches_found?:     number;
    uncovered_states?:    string[];
}

export enum Coverage {
    Full = "full",
    Partial = "partial",
}

export enum Status {
    Ok = "ok",
    Unavailable = "unavailable",
}

export interface CrashHistoryStretch {
    end_distance_m:      number;
    end_distance_mi:     number;
    geometry:            Array<number[]>;
    label?:              string;
    length_mi:           number;
    peak_crashes_per_km: number;
    recorded_crashes:    number;
    severity:            number;
    start_distance_m:    number;
    start_distance_mi:   number;
    states:              string[];
}

export enum Reason {
    ModelUnavailable = "model_unavailable",
    Ok = "ok",
    OutOfCoverage = "out_of_coverage",
}

/**
 * Error body for invalid geometry, malformed requests, unknown fixtures, or mock model
 * failures. These are not reason codes.
 */
export interface DifficultyError {
    details?: string[];
    error:    DifficultyErrorCode;
    message:  string;
}

export enum DifficultyErrorCode {
    InvalidGeometry = "invalid_geometry",
    InvalidRequest = "invalid_request",
    ModelError = "model_error",
    UnknownFixtureID = "unknown_fixture_id",
}
