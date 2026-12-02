# RomanianCnpValidator (Swift)

Validate, parse and generate Romanian personal numeric codes (CNP). Swift 5.7+, no dependencies, works on iOS, macOS, Linux and Windows.

Add it with Swift Package Manager (the `Package.swift` is at the repository root):

```swift
.package(url: "https://github.com/andyhatestheworld/romanian-cnp-validator.git", from: "1.0.0")
```

```swift
import RomanianCnpValidator

Cnp.isValid("1900101120013")                                        // true
Cnp.validationError("9900101120011")                                // .nifNotCnp (code "NIF_NOT_CNP")
try Cnp.parse("1900101120013").county.name                          // "Cluj"
try Cnp.generate(GenerateOptions(sex: .female, minAge: 18, maxAge: 30))
```

The full documentation lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme). It covers how a CNP is built, the control-digit algorithm, edge cases (foreign residents, code 70, NIF numbers) and the official sources behind every rule.

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
