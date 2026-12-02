---
name: add-language
description: The complete procedure for adding a new language package to romanian-cnp-validator (for example Ruby, Dart, Elixir or Kotlin Multiplatform), from toolchain setup to library, the 42 shared vectors and 39 mirrored api tests, playground, cross-check runner, CI job, README sections and final parity check. Use it whenever the user wants to add, port or support a new language or platform, asks "can we do X for language Y too", or wants a new package, even if they only describe it loosely ("let's also have a Ruby version").
---

# Add a new language

Nine languages exist (JavaScript/TypeScript, Python, PHP, C/C++, C#, Java, Go,
Rust, Swift). A new one is finished only when it is **indistinguishable** from them:
- the same rules and the same error codes and messages;
- the same 81 tests;
- a playground with the same commands;
- a cross-check runner, so the existing ~97,000-input comparison covers it;
- a CI job;
- the same README sections.

`references/checklist.md` lists every file to create or touch, with the conventions
each one follows. Work through it in order and tick it off in your task list. Skipping
an item is the usual way a language ends up "almost done".

## Before writing code

1. **Toolchain.** Check what is installed. If something is missing, ask the user. They
   have so far preferred a portable install in the gitignored `tools/` folder, with the
   official download and the checksum verified (`tools/php`, `tools/dotnet`, `tools/go`,
   `tools/rust`). Exceptions so far: Swift via winget at their request, and JDK and
   Visual Studio that were already present. Turn off telemetry (Go, .NET) and never edit
   the user's global configuration: the repository's `nuget.config` exists for that reason.
2. **Registry and name.** Check that `romanian-cnp-validator` (or the platform's convention)
   is free on the registry, and note how publishing works.
   Some registries read the manifest only from the repository root: Packagist and SwiftPM
   already do, which is why `composer.json` and `Package.swift` sit at the root and point
   into `packages/`. Go modules in a subfolder need prefixed tags
   (`packages/go/v1.0.0`). Note such quirks in the release skill.
3. **Idioms.** Design the API the way that language's developers expect: naming case, errors
   as exceptions, `Result` or return values, optional types, builders or option structs.
   Keep the behaviour identical. Look at the closest existing package (Go and Rust for
   explicit errors, C#/Java/Swift for typed OO, Python/PHP for dynamic languages).

## Building it

Follow `references/checklist.md`. The parts people get wrong:

- **Generated data.** County tables and, where the language has no JSON in its standard
  library, the test vectors come from `scripts/generate.py`. Add a generator function,
  and make the output stable under the language's formatter: rustfmt needed
  `#[rustfmt::skip]`, and gofmt-clean output was written directly. The verify-all step
  "generated files up to date" checks this.
- **Test parity.** 42 vector tests, one per vector, plus the 39 api tests mirrored
  one-to-one from `packages/python/tests/test_api.py`, with the same names, order and
  regression comments. Where a case cannot exist in the language (a non-string input,
  a malformed date object, an impossible enum value), replace it with the closest
  meaningful check and say so in a comment, as C#, Java, Go, Rust and Swift do. The
  count stays 81.
- **Strictness.** Turn on the strictest warnings-as-errors and linters the ecosystem has.
  Every package so far is clean at the highest level.
- **Dates.** Calendar dates only: no time zones, no clock-time arithmetic. Use a day-number
  algorithm (H. Hinnant's `days_from_civil`) when the standard library has no plain date
  type. Watch for duration overflow past about 292 years: Go needed Unix seconds.

## Done means

```bash
python .claude/skills/fix-across-languages/scripts/check_parity.py   # add the language to LANGUAGES first
bash .claude/skills/verify-all/scripts/verify_all.sh                 # add the language's steps first
```

Both pass. The cross-check prints `javascript == <newlang>` for all three reference
dates. The README examples for the new language were actually run and give the
outputs shown (see the update-readme skill).

Report to the user:
- the test counts;
- the linters used;
- what could not be verified locally (platforms only CI covers);
- the registry name and anything they must do themselves (accounts, tokens).
