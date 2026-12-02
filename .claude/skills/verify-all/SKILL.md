---
name: verify-all
description: Runs every check of the romanian-cnp-validator repository (the tests of all nine language packages, linters, type checkers, playgrounds, generated-file stability, README hygiene, parity between languages and the cross-language check against the independent oracle) and interprets the result. Use it before every commit or push, after any change to code, rules, spec files, generate.py or the README, whenever the user asks "does everything still pass", "run the tests", "is it ok", "verify", "check before commit", or wants to know which language is broken, even if they only mention one language.
---

# Verify everything

This repository promises that nine packages (JavaScript/TypeScript, Python, PHP,
C/C++, C#, Java, Go, Rust, Swift) give byte-identical results. A change that
passes in one language and breaks another is the most likely regression, so
"verified" always means all of them, not just the one you edited.

## Run it

From the repository root, in Git Bash (on Windows) or any POSIX shell:

```bash
bash .claude/skills/verify-all/scripts/verify_all.sh            # everything, about 5-8 minutes
bash .claude/skills/verify-all/scripts/verify_all.sh --quick    # skip the cross-check
bash .claude/skills/verify-all/scripts/verify_all.sh --only rust
```

Run it in the background when the tool timeout is short (it can exceed 2 minutes),
and read the summary at the end. Every step writes its full log to
`build/verify/<lang>-<step>.log`. Open the log of a failing step before you
guess at the cause.

The script finds tools on the PATH or in the gitignored `tools/` folder, where
this machine keeps portable PHP, .NET, Go and Rust. Swift and the JDK are
installed system-wide, and C/C++ uses Visual Studio 2022 through
`scripts/build-c.ps1`. A step whose toolchain is missing prints `SKIP`, which
does not count as a pass. Say so in your report instead of calling the run green.

## What each step proves

| Step | Catches |
|---|---|
| generated files up to date | someone edited `spec/` without running `python scripts/generate.py`, or edited a generated file by hand |
| README and file hygiene | non-ASCII symbols, control characters, broken `#anchors` (see the update-readme skill) |
| parity between languages | an error message, error code or county count that differs between packages (see fix-across-languages) |
| per-language tests | 42 shared vectors + 39 mirrored api tests in every language (81 per language; Python has 82 because of one doctest) |
| linters / type checkers | tsc, mypy --strict, phpstan max, MSVC /W4 /WX, javac -Werror + javadoc, go vet + gofmt, clippy -D warnings + rustfmt |
| playgrounds | `test vectors` and `test mine` of every terminal playground still pass (the browser one is not automated: open `examples/javascript/playground.html` and click the buttons) |
| JS dist/ matches the source | `packages/javascript/dist` is committed for the GitHub CDN; a source change needs `npm run build` and a commit of `dist/` |
| cross-check | ~97,000 inputs x 3 reference dates through every language, compared byte for byte, plus `oracle.py` |

## Reading failures

- **Only one language fails a vector or api test.** That package's logic
  diverged. Compare it with Python (`packages/python/src/romanian_cnp_validator/_cnp.py`),
  the most readable implementation, then follow the fix-across-languages skill.
- **The cross-check prints `javascript != <lang>`.** The diff lines show the CNP and both outputs.
  Add that CNP to `spec/test-vectors.json` so the case becomes a permanent test, then fix.
- **The oracle disagrees with every language.** Either all packages share a bug, or the rule changed
  and `scripts/cross-check/oracle.py` was not updated. Check the official source in the
  README References before deciding which side is right.
- **The generated-files step fails.** Run `python scripts/generate.py` and commit what changed.
  Never hand-edit files marked "AUTO-GENERATED" / "Code generated ... DO NOT EDIT".
- **A toolchain error, not a test failure.** Examples: Swift's `_SH_DENYNO`, `cmake` not found,
  `vswhere` messages. The Windows notes in the README cover the known ones. Report it as
  an environment problem, not as a code regression.

## Report

End with a short table: every step, PASS/FAIL/SKIP, and for each failure the
one-line cause you found in its log. State plainly what was not verified (SKIP
steps, the browser playground, platforms only CI covers: Linux/macOS GCC and
Clang, older Python/PHP/Java/Rust versions).
