// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "DifficultyRoundtrip",
    platforms: [.macOS(.v13)],
    targets: [
        .executableTarget(
            name: "DifficultyRoundtrip",
            path: "Sources"
        ),
    ]
)
