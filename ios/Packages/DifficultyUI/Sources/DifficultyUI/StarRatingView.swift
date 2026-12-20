import DifficultyAPI
import SwiftUI

/// Renders difficulty display state only — no scoring, no server reason.
public struct StarRatingView: View {
    public var state: DifficultyDisplayState

    public init(state: DifficultyDisplayState) {
        self.state = state
    }

    public var body: some View {
        switch state {
        case .loading:
            Text("Loading…")
        case let .notEnoughData(hint):
            Text("Not enough data — \(hintCopy(hint))")
        case let .rated(stars):
            Text(String(format: "%.1f / 5", stars))
                .accessibilityLabel("Safety rating \(formatStars(stars)) out of 5, where 5 is safest")
        }
    }

    private func hintCopy(_ hint: NotEnoughDataHint) -> String {
        switch hint {
        case .outsideCoverage:
            return "Outside our coverage area"
        case .tryAgain:
            return "Try again later"
        }
    }

    private func formatStars(_ stars: Double) -> String {
        stars.truncatingRemainder(dividingBy: 1) == 0
            ? String(format: "%.0f", stars)
            : String(format: "%.1f", stars)
    }
}
