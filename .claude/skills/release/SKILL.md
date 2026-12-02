---
name: release
description: How to release a version of romanian-cnp-validator. It covers bumping every package and README to the new version with one script, verifying, committing, pushing, watching CI, tagging (including the Go subfolder tag) and publishing to npm, PyPI, Packagist, NuGet, Maven Central, crates.io, the Go proxy and the Swift Package Index, with the steps only the account owner can do clearly separated. Use it whenever the user talks about a release, a version number (1.0.0, a patch or minor bump), publishing, pushing to GitHub for the first time, tags, registries or "making it available" to developers.
---

# Releasing

A release touches ten manifests, the READMEs, two git tags and up to eight registries.
Doing it from memory is how one package ends up a version behind.
Work through the steps in order, and stop at each point that needs the user.

## What you do, and what only the owner can do

You may change files, run checks, commit, and push or tag *when the user asks*.
Publishing uses the owner's accounts, so the owner does all of the following:
- creates accounts, API tokens and GPG keys;
- logs in;
- runs the final publish commands that need a secret.

Never type, store or echo a token or password, and never put one in a file in the
repository. Give the exact command and let the owner run it. Commits and tags carry
no AI co-author line (CLAUDE.md).

## 1. Prepare

1. **Choose the version.** Use semver: breaking API change means major; new feature or
   rule addition means minor; a fix means patch. A changed validation rule is at least
   minor, because users' data can flip.
2. **Bump everything at once**, then read the diff:
   ```bash
   python .claude/skills/release/scripts/bump_version.py X.Y.Z --check   # preview
   python .claude/skills/release/scripts/bump_version.py X.Y.Z
   ```
   If a pattern no longer matches, the script writes nothing. Fix the rule in the script
   instead of editing versions by hand.
3. **Rebuild the committed JS bundle** (`cd packages/javascript && npm run build`) and run
   the full verify-all skill. Everything green, or stop.
4. **Commit** with a message like `Release X.Y.Z`, summarising user-visible changes.

## 2. Push and watch CI

- **First push only:** the user creates the GitHub repository `andyhatestheworld/romanian-cnp-validator`.
  Make it public: CI minutes are unlimited for public repositories, while macOS jobs on private
  ones consume the free quota 10x faster. Then `git remote add origin ...` and `git push -u origin main`.
  Then the user sets Settings > Pages > Source to "GitHub Actions", so `pages.yml` publishes the live demo
  (`site/index.html`) at `https://andyhatestheworld.github.io/romanian-cnp-validator/`.
- **Watch the run.** The first run is the first time the code meets Linux/macOS GCC and Clang,
  Python 3.11-3.15, PHP 8.3-8.6, Go 1.26+, Node 22-26, Java 17/25, Rust 1.70 and Swift on macOS/Linux. Expect possible
  platform fixes. For each failing job, read the log, reproduce locally if you can, fix in every
  affected language (fix-across-languages skill), and push again. Do not tag until CI is green.

## 3. Tag

```bash
git tag -a vX.Y.Z -m "Release X.Y.Z"
git tag -a packages/go/vX.Y.Z -m "Go module X.Y.Z"   # Go modules in a subfolder need this prefix
git push origin vX.Y.Z packages/go/vX.Y.Z
```

Then the user creates a GitHub Release from `vX.Y.Z`, with notes from the commit log.
The tag alone already enables:
- jsDelivr from GitHub (`@vX.Y.Z`);
- CMake `FetchContent` (`GIT_TAG vX.Y.Z`);
- SwiftPM (`from: "X.Y.Z"`; SwiftPM accepts the `v` prefix);
- Go (`go get ...@vX.Y.Z`).

## 4. Publish

`references/registries.md` has the one-time setup and the exact publish command for each
registry, plus how to verify the result. Usual order: npm, PyPI, NuGet, crates.io and
Maven Central (owner runs the commands), then Packagist and the Swift Package Index (web
forms, once), then confirm Go via `proxy.golang.org`.

After each publish, check the real result:
- the registry page shows X.Y.Z;
- a clean install works (for example `npm view romanian-cnp-validator version`, `pip index versions ...`);
- the CDN URL in the README returns the file.

## 5. Report

For each registry: published, pending owner action (and which), or failed (and why).
Report the tags pushed and the CI status. Update any notes about the next steps.
