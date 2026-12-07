import Foundation

/// UI-facing difficulty state. Server `Reason` stays API-only.
public enum NotEnoughDataHint: Sendable, Equatable {
    case outsideCoverage
    case tryAgain
}

public enum DifficultyDisplayState: Sendable, Equatable {
    case rated(stars: Double)
    case notEnoughData(hint: NotEnoughDataHint)
    case loading
}

public enum DifficultyContractError: Error, Sendable {
    case http4xx(statusCode: Int, body: Data?)
}

public enum DifficultyTransportFailure: Sendable {
    case http(statusCode: Int, body: Data?)
    case network
    case timeout
}

/// Maps API success or transport failure to UI display state.
/// `out_of_coverage` → outsideCoverage; `model_unavailable` / 5xx / network / timeout → tryAgain.
/// 4xx is a contract error (thrown), not a display state.
public func mapDifficultyToDisplayState(
    response: DifficultyResponse? = nil,
    failure: DifficultyTransportFailure? = nil,
    loading: Bool = false
) throws -> DifficultyDisplayState {
    if loading {
        return .loading
    }

    if let failure {
        switch failure {
        case let .http(statusCode, body) where (400..<500).contains(statusCode):
            throw DifficultyContractError.http4xx(statusCode: statusCode, body: body)
        case .http, .network, .timeout:
            return .notEnoughData(hint: .tryAgain)
        }
    }

    guard let response else {
        return .notEnoughData(hint: .tryAgain)
    }

    switch response.reason {
    case .ok:
        guard let stars = response.stars else {
            return .notEnoughData(hint: .tryAgain)
        }
        return .rated(stars: stars)
    case .outOfCoverage:
        return .notEnoughData(hint: .outsideCoverage)
    case .modelUnavailable:
        return .notEnoughData(hint: .tryAgain)
    }
}
