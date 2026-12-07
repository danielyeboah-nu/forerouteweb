// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "DifficultyAPI",
    platforms: [.iOS(.v17)],
    products: [
        .library(name: "DifficultyAPI", targets: ["DifficultyAPI"]),
    ],
    targets: [
        .target(
            name: "DifficultyAPI",
            path: "Sources/DifficultyAPI"
        ),
    ]
)
