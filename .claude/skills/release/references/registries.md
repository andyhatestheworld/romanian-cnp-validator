# Registries: setup and publish

`.github/workflows/release.yml` publishes everything when a tag `vX.Y.Z` is pushed. This file
explains how each registry is wired, what was done once by hand, and how to check the result.
The owner does every login, token, 2FA prompt and web form; never type or store a secret.

| Package | Registry | Name | How it is published |
|---|---|---|---|
| JavaScript/TS | npm (+ jsDelivr/unpkg) | `romanian-cnp-validator` | release.yml, trusted publishing |
| Python | PyPI | `romanian-cnp-validator` | release.yml, trusted publishing |
| Rust | crates.io | `romanian-cnp-validator` | release.yml, trusted publishing |
| C# | NuGet | `RomanianCnpValidator` | release.yml, trusted publishing (NuGet/login) |
| Java/Kotlin | Maven Central | `io.github.andyhatestheworld:romanian-cnp-validator` | release.yml, user token + GPG (repository secrets) |
| PHP | Packagist | `andyhatestheworld/romanian-cnp-validator` | Packagist reads the tag (root `composer.json`) |
| Go | Go module proxy | `github.com/andyhatestheworld/romanian-cnp-validator/packages/go` | the tag `packages/go/vX.Y.Z` |
| Swift | SwiftPM | root `Package.swift` | the tag `vX.Y.Z` |
| C/C++ | none | CMake `FetchContent` | the tag `vX.Y.Z` |

Every trusted publisher entry uses: owner `andyhatestheworld`, repository
`romanian-cnp-validator`, workflow `release.yml`, no environment. Renaming the workflow file
or adding an environment breaks all of them.

## How the release workflow behaves

- `check` refuses to run unless every package is at the tag's version (`bump_version.py --check`).
- Each registry job first checks whether the version is already published and skips it, so a
  failed run can be re-run ("Re-run failed jobs") without errors from the registries that worked.
- "Run workflow" with a `tag` input publishes an existing tag using the workflow from `main`.
  It refuses if any package source changed since the tag; only the publishing setup may differ.
  Use it to add a registry to a version that is already tagged, never to move a tag.
- `github-release` runs last and creates the GitHub Release if it does not exist.

## One-time setup (already done for 1.0.0)

- **npm** and **crates.io** cannot trust a workflow for a package that does not exist yet, so the
  very first version was published by hand (`npm login` + `npm publish --access public`;
  `cargo login <token>` + `cargo publish`). Then the trusted publisher was added in the
  package settings. npm needs npm 11.5+ in CI, hence Node 24 in that job.
- **PyPI** accepted a "pending publisher" before the project existed.
- **NuGet**: a policy at nuget.org/account/trustedpublishing, glob `RomanianCnpValidator`, scope
  "push new packages and package versions". The workflow passes the profile name in `NuGet/login`.
- **Packagist**: the repository URL was submitted once; the GitHub integration picks up new tags.
- **Maven Central**: namespace `io.github.andyhatestheworld` verified through GitHub; a user
  token from central.sonatype.com (expires 2028-01-31) in the secrets `MAVEN_CENTRAL_USERNAME`
  and `MAVEN_CENTRAL_PASSWORD`; an RSA 4096 signing key, fingerprint
  `08967935024CFF00075D7A16D6B88B917A940F32` (expires 2029-12-01), in `GPG_PRIVATE_KEY` and
  `GPG_PASSPHRASE`. The `release` profile in `packages/java/pom.xml` signs and uploads. The
  workflow checks that the imported key has that fingerprint before publishing.

## Known pitfalls (seen while releasing 1.0.0)

- **Git for Windows' gpg 2.4** creates `~/.gnupg/common.conf` with `use-keyboxd`, but ships no
  keyboxd: "can't connect to the keyboxd". Remove that line (only safe while the folder has no keys).
- **`gpg --send-keys` can fail silently** when port 11371 is blocked. Upload over HTTPS instead
  (keyserver.ubuntu.com `/pks/add`, keys.openpgp.org `/vks/v1/upload`) and check
  `https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x<fingerprint>`.
- **Maven Central "Could not find a public key by the key fingerprint"** right after uploading a
  new key: propagation delay. Wait, then publish again; a failed deployment publishes nothing.
- **Trusted publishing "No Trusted Publishing config found"**: the registry form is missing or a
  field differs from the values above.
- npm briefly showed a `0.0.0-stage` version during the first manual publish; `latest` stayed
  correct. Check the versions tab after a manual publish.

## Verify after a release

- npm: `npm view romanian-cnp-validator version`, then install in an empty folder.
- PyPI: `pip download romanian-cnp-validator==X.Y.Z --no-deps` (needs Python 3.11+ to install).
- crates.io and docs.rs: `https://docs.rs/romanian-cnp-validator/X.Y.Z`.
- NuGet: `https://api.nuget.org/v3-flatcontainer/romaniancnpvalidator/index.json` (indexing takes 10-60 min).
- Maven Central: `https://repo1.maven.org/maven2/io/github/andyhatestheworld/romanian-cnp-validator/X.Y.Z/` (up to 30 min).
- Packagist: `https://repo.packagist.org/p2/andyhatestheworld/romanian-cnp-validator.json`.
- Go: `https://proxy.golang.org/github.com/andyhatestheworld/romanian-cnp-validator/packages/go/@v/list`;
  ask pkg.go.dev to index with `curl -X POST -H "Content-Length: 0" https://pkg.go.dev/fetch/<module>@vX.Y.Z`.
- CDN: `https://cdn.jsdelivr.net/npm/romanian-cnp-validator@<major>/dist/cnp.min.js` and the
  GitHub variant `@vX.Y.Z`.
