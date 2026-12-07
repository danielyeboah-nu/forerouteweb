// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "DifficultyUI",
    platforms: [.iOS(.v17)],
    products: [
        .library(name: "DifficultyUI", targets: ["DifficultyUI"]),
    ],
    targets: [
        .target(
            name: "DifficultyUI",
            path: "Sources/DifficultyUI"
        ),
    ]
)
