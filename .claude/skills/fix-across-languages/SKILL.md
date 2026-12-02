---
name: fix-across-languages
description: The procedure for any change to how a CNP is validated, parsed or generated in romanian-cnp-validator, whether it is a bug found in one language, a new or changed rule (for example a new county code, a law change, a new edge case), a changed error message, or a generator fix. It makes the change once in the spec and tests, then identically in all nine packages (JavaScript/TypeScript, Python, PHP, C/C++, C#, Java, Go, Rust, Swift), and proves parity. Use it whenever the user reports wrong behaviour in any package, says "this CNP should be valid/invalid", mentions a legal or official change to the CNP, wants to change an error message, or asks to fix something "in all languages", even if they name just one language.
---

# Fix or change behaviour across all languages

The project's core promise is that every package behaves identically and that every
rule is backed by an official source. A fix applied to one language only breaks that
promise silently. This procedure keeps all nine in step and leaves a test behind,
so the same mistake cannot come back.

Most past bugs were found this way: a test passed in eight languages and failed in
the ninth, or the cross-check showed one differing line. Trust those signals, and
do not "fix" the test to match one implementation.

## 1. Decide what the correct behaviour is

- **For a rule question** (is this CNP valid?), the answer comes from the official sources
  listed in the README References: legislatie.just.ro, mai.gov.ro, igi.mai.gov.ro,
  ANAF, PRADO. Wikipedia, blogs and other validators are context, not proof.
  If no official text covers the case, say so to the user before changing anything.
  The established pattern for gaps is to make the behaviour visible in the API,
  as `centuryInferred` does for residents.
- **For a bug** (implementations disagree), the correct output is whatever the rules in the
  README say. `scripts/cross-check/oracle.py` is a short, independent reading of those
  rules. Use it as a tie-breaker, and update it only when the rule itself changes.

## 2. Pin it down with a test first

Add the case to `spec/test-vectors.json`: under `valid` with the full `expected` block,
or under `invalid` with the `error` code. Compute the control digit independently
(weights `279146358279`, remainder 10 becomes 1), and keep `referenceDate` at
2026-12-01 so the vector never goes stale. Then run:

```bash
python scripts/generate.py   # regenerates the vectors for C, Java, Rust, Swift and the browser playground
```

The new vector now fails somewhere, and that failure is the proof that the test is useful.

For generator-only problems, which vectors cannot express, add a regression assertion
to the mirrored api test of **every** language instead, inside the existing test that
covers that area. The api test files mirror each other one-to-one: Python has
`test_x`, JS has `it('x')`, Rust has `fn x()`, and so on. Keep them that way, and keep the
"Regression: ..." comment wording identical. The list of files is in
`references/package-map.md`.

## 3. Change all nine packages

Read `references/package-map.md` for where the logic lives in each language and
which files are generated. Make the same change in each, in the same order as the
other packages' code: check order matters, because the first failing check decides the
error code. Rules of thumb:

- **County data** (codes, names, `validUntil`) lives only in `spec/counties.json`.
  Edit it there, run `python scripts/generate.py`, and never hand-edit the generated
  county tables.
- **Error messages** are copied verbatim into every package. If one changes, change all
  nine, and the `ERRORS` table in `scripts/check_parity.py` of this skill.
- **A changed rule** also means updating `scripts/cross-check/oracle.py`, which deliberately
  does not read the spec, plus the README "Edge cases" section and References,
  via the update-readme skill.
- **The algorithm page.** `docs/algorithm.md` describes every step in pseudocode. Update it
  for any change to a check, the resident century, age or the generator. If the order of
  the checks changes, also update `CHECK_ORDER` in `scripts/check_parity.py`.
- **JavaScript** ships a committed build, so run `npm run build` in `packages/javascript`
  and commit `dist/` too.

## 4. Prove parity

```bash
python .claude/skills/fix-across-languages/scripts/check_parity.py   # seconds: messages, codes, files, my_tests.txt
bash .claude/skills/verify-all/scripts/verify_all.sh                 # minutes: all tests, linters, playgrounds, cross-check
```

Both must pass. If the cross-check reports `javascript != <lang>`, the printed lines
show the exact CNP. Add it as a vector (step 2) and fix that language.

## 5. Report

Tell the user:
- the official source behind the behaviour;
- which vector or regression test now guards it;
- which packages changed;
- the verify-all summary.

Mention anything left for them: a README wording to review, or a version bump if
the change is user-visible (see the release skill). Do not commit unless asked.
Commit messages carry no AI co-author line; see CLAUDE.md.
