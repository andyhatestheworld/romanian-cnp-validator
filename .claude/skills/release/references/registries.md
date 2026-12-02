# Registries: setup and publish

The owner runs every command that uses a secret. Paths are relative to the
repository root. Replace X.Y.Z with the version.

| Package | Registry | Name |
|---|---|---|
| JavaScript/TS | npm (+ jsDelivr/unpkg CDN) | `romanian-cnp-validator` |
| Python | PyPI | `romanian-cnp-validator` (import `romanian_cnp_validator`) |
| PHP | Packagist | `andyhatestheworld/romanian-cnp-validator` (root `composer.json`) |
| C# | NuGet | `RomanianCnpValidator` |
| Java/Kotlin | Maven Central | `io.github.andyhatestheworld:romanian-cnp-validator` |
| Go | Go module proxy | `github.com/andyhatestheworld/romanian-cnp-validator/packages/go` |
| Rust | crates.io | `romanian-cnp-validator` |
| Swift | SwiftPM (git tags) + Swift Package Index | root `Package.swift`, product `RomanianCnpValidator` |
| C/C++ | none (CMake FetchContent from the git tag) | `romanian_cnp::romanian_cnp` |

## npm
- **One-time setup:** an npmjs.com account with two-factor auth, then `npm login`.
- **Publish:** `cd packages/javascript && npm publish`. `prepublishOnly` runs typecheck, tests and build.
- **Verify:** `npm view romanian-cnp-validator version`, and the README CDN URL `cdn.jsdelivr.net/npm/romanian-cnp-validator@X/dist/cnp.min.js`.

## PyPI
- **One-time setup:** a pypi.org account with 2FA, then an API token (scope: this project after the first upload).
- **Publish:** `cd packages/python && python -m build && python -m twine upload dist/*` (twine asks for the token; user `__token__`).
- **Verify:** `pip index versions romanian-cnp-validator`, or a clean venv `pip install romanian-cnp-validator==X.Y.Z`.

## Packagist
- **One-time setup:** sign in at packagist.org with GitHub, Submit the repository URL, and enable the GitHub
  integration so new tags update automatically.
- **Publish:** nothing to run. Packagist reads the `vX.Y.Z` tag. `composer.json` deliberately has no `version` field.
- **Verify:** the package page lists X.Y.Z, and `composer require andyhatestheworld/romanian-cnp-validator:^X.Y` works in a scratch folder.

## NuGet
- **One-time setup:** a nuget.org account, then an API key scoped to `RomanianCnpValidator` (push).
- **Publish:** `dotnet pack packages/csharp/src/RomanianCnpValidator -c Release -o build/nuget`, then
  `dotnet nuget push build/nuget/RomanianCnpValidator.X.Y.Z.nupkg --api-key <key> --source https://api.nuget.org/v3/index.json`.
- **Verify:** nuget.org shows the package after validation (minutes), and `dotnet add package RomanianCnpValidator --version X.Y.Z` works.

## Maven Central (the most setup)
- **One-time setup:**
  1. A central.sonatype.com account, signed in with GitHub. The namespace `io.github.andyhatestheworld` is verified automatically.
  2. Generate a user token, and put it in `~/.m2/settings.xml` as `<server><id>central</id>...` (outside the repository).
  3. A GPG key: `gpg --full-generate-key`, then publish the public key with `gpg --keyserver keyserver.ubuntu.com --send-keys <id>`.
  4. Add a `release` profile to `packages/java/pom.xml` with `maven-gpg-plugin` (sign) and
     `org.sonatype.central:central-publishing-maven-plugin` (publishingServerId `central`, autoPublish as wanted).
     This is **not in the pom yet**; add it in the first release and verify it with `./mvnw -P release verify`.
- **Publish:** `cd packages/java && ./mvnw -P release deploy`. Validation and publishing then show on the Central portal.
- **Verify:** `https://repo1.maven.org/maven2/io/github/andyhatestheworld/romanian-cnp-validator/X.Y.Z/` exists. It can take up to 30 minutes.

## crates.io
- **One-time setup:** log in at crates.io with GitHub, create an API token, then `cargo login` (it asks for the token).
- **Publish:** `cd packages/rust && cargo package --list` (review the files), then `cargo publish`.
- **Verify:** crates.io shows X.Y.Z, and docs.rs builds the documentation within minutes.

## Go
- **Publish:** pushing the tag `packages/go/vX.Y.Z` is the release. Trigger indexing with
  `GOPROXY=https://proxy.golang.org go list -m github.com/andyhatestheworld/romanian-cnp-validator/packages/go@vX.Y.Z`.
- **Verify:** pkg.go.dev shows the version (request it on the page if it does not appear).

## Swift
- **Publish:** pushing the tag `vX.Y.Z` is the release.
- **One-time setup:** submit the repository at swiftpackageindex.com (add-a-package form, via GitHub).
- **Verify:** a scratch package with `.package(url: ..., from: "X.Y.Z")` resolves with `swift package resolve`.

## C/C++
- **Publish:** the tag is the release. vcpkg/Conan recipes are optional later work.
