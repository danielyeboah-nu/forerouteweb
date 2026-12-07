export interface DifficultyRequest {
    destination?: LngLat;
    /**
     * Mock/QA only: select a deterministic fixture response
     */
    fixture_id?: string;
    origin?:     LngLat;
    segments:    Segment[];
    source?:     RouteSource;
}

export interface LngLat {
    lat:   number;
    lng:   number;
    name?: string;
}

export interface Segment {
    departure?: Date;
    distance_m: number;
    end?:       LngLat;
    eta?:       Date;
    polyline?:  Array<number[]>;
    road_type?: RoadType;
    source?:    RouteSource;
    start?:     LngLat;
    weather?:   WeatherCondition;
}

export enum RoadType {
    Arterial = "arterial",
    Bridge = "bridge",
    Highway = "highway",
    Mountain = "mountain",
    Residential = "residential",
    Tunnel = "tunnel",
    Unknown = "unknown",
}

export enum RouteSource {
    Mapbox = "mapbox",
    Mapkit = "mapkit",
    Other = "other",
}

export interface WeatherCondition {
    dew_point:               number;
    humidity:                number;
    precipitation_intensity: number;
    precipitation_type:      PrecipitationType;
    temperature:             number;
    visibility:              number;
    wind_speed:              number;
}

export enum PrecipitationType {
    FreezingRain = "freezing_rain",
    None = "none",
    Rain = "rain",
    Sleet = "sleet",
    Snow = "snow",
}

export interface DifficultyResponse {
    mapping_version: string;
    reason:          Reason;
    stars:           number | null;
}

export enum Reason {
    ModelUnavailable = "model_unavailable",
    Ok = "ok",
    OutOfCoverage = "out_of_coverage",
}
