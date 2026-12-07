import DifficultyAPI
import SwiftUI

/// Single reusable difficulty view for list + detail.
/// Renders API `stars` / `reason` only — no scoring.
public struct StarRatingView: View {
    public var stars: Double?
    public var reason: Reason

    public init(stars: Double?, reason: Reason) {
        self.stars = stars
        self.reason = reason
    }

    public var body: some View {
        Group {
            if reason == .ok, let stars {
                Text(String(format: "%.1f / 5", stars))
            } else {
                Text("Not enough data")
            }
        }
    }
}
