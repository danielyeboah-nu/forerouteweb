// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "DifficultyUI",
    platforms: [.iOS(.v17)],
    products: [
        .library(name: "DifficultyUI", targets: ["DifficultyUI"]),
    ],
    dependencies: [
        .package(path: "../DifficultyAPI"),
    ],
    targets: [
        .target(
            name: "DifficultyUI",
            dependencies: ["DifficultyAPI"],
            path: "Sources/DifficultyUI"
        ),
    ]
)
