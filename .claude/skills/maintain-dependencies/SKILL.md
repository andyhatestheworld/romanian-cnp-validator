---
name: maintain-dependencies
description: Periodic maintenance of romanian-cnp-validator - updating dev dependencies and tool versions in every package, keeping the CI matrix on supported language versions (adding new Python/PHP/Java/Go/Rust/Swift/.NET/Node releases, dropping end-of-life ones), updating GitHub Actions versions and the portable toolchains in tools/, and the yearly check that the official CNP rules (laws, county and sector codes) have not changed. Use it whenever the user mentions updates, outdated or vulnerable dependencies, Dependabot, npm audit, a new language version release, end of life, "maintenance", "is the project still up to date", or a routine monthly/yearly check, even if they name only one package.
---

# Maintaining dependencies and versions

The library code has no runtime dependencies. Maintenance is about three things:
- the tools that test and build it;
- the language versions it promises to support;
- the official rules it encodes.

Each update is small, but skipping them for a year turns into a weekend of breakage.

## What runs on its own

GitHub does the routine part; this skill is for acting on what it reports.

| What | When | Where |
|---|---|---|
| Dependabot pull requests for GitHub Actions, npm, pip, Composer, NuGet and Maven (minor and patch grouped) | monthly | `.github/dependabot.yml` |
| A full CI run, to catch new runner images and tool releases that break the build | 1st of every month, and on demand ("Run workflow") | `schedule` in `.github/workflows/ci.yml` |
| An issue with the yearly checklist (versions, deprecated CI, official rules) | 15 January | `.github/workflows/yearly-review.yml` |

To change a schedule, edit the `interval` (Dependabot: daily, weekly, monthly) or the `cron` line.
The cron fields are minute, hour, day of month, month and day of week, in UTC.

**Handling a Dependabot pull request:** if CI is green and it is a minor or patch update, merge it.
For a major update, read the release notes first, then follow "Routine" step 3 below.

**Deprecation warnings in CI** (for example "Node.js 20 is deprecated" on an action, or a runner
image that lost a language version): these show as annotations on a run. Run
`python .claude/skills/maintain-dependencies/scripts/check_versions.py`: it lists actions with a
newer major version and end-of-life or missing language versions in the CI matrix, with dates
from endoflife.date. Update action majors directly. For language versions, follow the ground rules.

## Ground rules

- **One kind of change per commit:** dev deps of one package, the CI matrix, the actions, rules.
  A failure is then easy to bisect.
- **Never raise a minimum supported version silently.** The minimums are a promise in the README
  and the manifests:
  - Python `requires-python`;
  - PHP `require.php`;
  - Java release 17;
  - Go `go 1.26`;
  - Rust `rust-version = "1.70"`;
  - `swift-tools-version:5.7`;
  - the C standard.

  Raising one is a breaking change: ask the user, and change the README and CI in the same commit.
- **Downloads need the user's OK.** That covers new toolchains in `tools/`, a new JDK or Swift,
  `npm install` of a new major, and so on. Name what and from where.
- After every change, run the verify-all skill. A dependency bump that "only touches tests" can
  still change generated output or lint results.

## Where the versions live

| Package | Dev dependencies | Minimum supported | CI matrix job |
|---|---|---|---|
| JavaScript | `packages/javascript/package.json` devDependencies (+ lock file) | `engines` / README | `javascript` (node-version) |
| Python | `packages/python/pyproject.toml` `[project.optional-dependencies] dev` | `requires-python` | `python` matrix |
| PHP | root `composer.json` `require-dev` (+ `packages/php` if present) | `require.php` | `php` matrix |
| C/C++ | none (CMake only) | `cmake_minimum_required`, C standard in `packages/c/CMakeLists.txt` | `c-cpp` matrix (gcc/clang/msvc/macOS) |
| C# | `packages/csharp/tests/*/*.csproj` PackageReference | `TargetFramework(s)` | `csharp` (dotnet-version) |
| Java | `packages/java/pom.xml` junit-bom and plugin versions; `.mvn/wrapper/maven-wrapper.properties` | `maven.compiler.release` | `java` matrix |
| Go | `packages/go/go.mod` (no deps) | `go` line | `go` matrix |
| Rust | `packages/rust/Cargo.toml` (no deps) | `rust-version` | `rust` matrix (MSRV + stable) |
| Swift | root `Package.swift` (no deps) | `swift-tools-version`, platforms | `swift` matrix |
| CI itself | `uses: actions/...@vN` in `.github/workflows/ci.yml` | | all jobs |

## Routine (monthly or before a release)

1. **See what is outdated**, without changing anything:
   - `cd packages/javascript && npm outdated && npm audit`;
   - in the Python venv: `pip list --outdated`;
   - `tools/php/php.exe tools/composer.phar outdated --direct`;
   - `dotnet list packages/csharp/tests/RomanianCnpValidator.Tests package --outdated`;
   - `./mvnw versions:display-plugin-updates versions:display-dependency-updates` (from `packages/java`);
   - GitHub Actions: compare each `@vN` with its latest release.
2. **Minor and patch updates:** apply them per package, run that package's steps
   (`verify_all.sh --only <lang>`), and commit.
3. **Major updates** (vitest 4, phpunit 12, junit 7, ...): read the migration notes first,
   change the test code if needed, and keep the test count. All 81 tests must still run;
   compare the number before and after.
4. **Language versions in CI:**
   - add a new stable release to the matrix when it ships (Python each October, PHP each November,
     a Java LTS every two years, Go every six months);
   - drop a version from the matrix only once it is end-of-life *and* the user agrees, because it
     raises the minimum.
   - Check the end-of-life dates on the official release pages (python.org, php.net,
     go.dev, endoflife.date as a summary).
5. **Local toolchains in `tools/`** are a convenience, not a requirement. Update them only when
   a check needs the newer version, after asking.

## Yearly: are the CNP rules still current?

This is the part that changes results for users, so it gets an official-source check:
1. For **every act in the README References**, open the consolidated text on legislatie.just.ro
   (or the issuer's site) and look for amendments since the last check:
   - OUG 97/2005 art. 6 and HG 1375/2006 art. 14-15 (CNP structure);
   - OUG 194/2002, OUG 102/2005 and HG 1251/2006 (foreigners, S=7/8);
   - HG 64/2011 (Bucharest sectors).

   Also check:
   - mai.gov.ro news (for example a change like the 2024 county code 70);
   - the PRADO entries for new Romanian residence documents;
   - ANAF form structures for the NIF (S=9).
2. Compare with `spec/counties.json`, the century rules and the README "Edge cases" section.
3. Report each finding with the act, its article and its link. A real change goes through the
   fix-across-languages skill. "No change found" is also a result: say what was searched and when.

## Report

Write one table: package, what was updated, from which version to which, and the verify result.
Then list what was deliberately left (majors postponed, versions kept), with the reason, and
the outcome of the rules check if it was done.
