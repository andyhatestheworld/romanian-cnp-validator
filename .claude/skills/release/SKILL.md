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

The repository is public and Pages is already enabled (Source: GitHub Actions). Push the release
commit to `main` and wait for CI to be green on every job. Fix failures first (fix-across-languages
skill for code, maintain-dependencies for runners and versions). Never tag a red commit.

## 3. Tag: this publishes

```bash
git tag -a vX.Y.Z -m "Release X.Y.Z"
git tag -a packages/go/vX.Y.Z -m "Go module X.Y.Z"   # Go modules in a subfolder need this prefix
git push origin vX.Y.Z packages/go/vX.Y.Z
```

Pushing `vX.Y.Z` starts `.github/workflows/release.yml`, which publishes to npm, PyPI, crates.io,
NuGet and Maven Central, then creates the GitHub Release. Ask the user before pushing a tag:
it publishes to public registries and cannot be undone. Never move or delete a pushed tag
(the Go proxy and the registries keep what they saw); release a new patch version instead.

The tags alone also release Go, Swift (SwiftPM), PHP (Packagist) and C/C++ (CMake FetchContent),
and make the jsDelivr GitHub URL `@vX.Y.Z` work.

## 4. Watch the release and verify

- `tools/gh/bin/gh run watch <id>` on the Release run. If a job fails, read its log, fix the cause
  (often a registry setting, see the pitfalls in `references/registries.md`) and use
  "Re-run failed jobs": jobs whose version is already published skip themselves.
- Then check every registry with the commands in `references/registries.md`. NuGet and Maven
  Central take up to an hour to show a new version; say so instead of reporting a failure.

## 5. Report

For each registry: published, pending owner action (and which), or failed (and why).
Report the tags pushed and the CI status. Update any notes about the next steps.
