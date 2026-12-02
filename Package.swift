// swift-tools-version:5.7
// Swift Package Manager reads Package.swift from the repository root only, so it
// lives here and points at packages/swift (like composer.json does for PHP).
import PackageDescription

let package = Package(
    name: "RomanianCnpValidator",
    products: [
        .library(name: "RomanianCnpValidator", targets: ["RomanianCnpValidator"]),
    ],
    targets: [
        .target(
            name: "RomanianCnpValidator",
            path: "packages/swift/Sources/RomanianCnpValidator"
        ),
        .testTarget(
            name: "RomanianCnpValidatorTests",
            dependencies: ["RomanianCnpValidator"],
            path: "packages/swift/Tests/RomanianCnpValidatorTests"
        ),
        // Not products: only built from this repository.
        .executableTarget(
            name: "cnp-playground",
            dependencies: ["RomanianCnpValidator"],
            path: "examples/swift",
            exclude: ["my_tests.txt"]
        ),
        .executableTarget(
            name: "cnp-cross-check",
            dependencies: ["RomanianCnpValidator"],
            path: "scripts/cross-check/swift"
        ),
    ]
)
