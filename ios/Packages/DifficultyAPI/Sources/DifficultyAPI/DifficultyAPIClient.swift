import Foundation

/// Client boundary for `POST /api/difficulty`.
/// Uses generated contract types from `contracts/difficulty/generated/swift` (copied or linked by the app target).
/// No on-device scoring — stars and reason come from the hosted API only.
public struct DifficultyAPIClient: Sendable {
    public var baseURL: URL

    public init(baseURL: URL) {
        self.baseURL = baseURL
    }

    public func difficultyURL() -> URL {
        baseURL.appendingPathComponent("api/difficulty")
    }
}
