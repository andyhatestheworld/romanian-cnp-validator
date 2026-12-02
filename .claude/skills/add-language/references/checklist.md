# New language checklist

Replace `<lang>` with the folder name (for example `ruby` or `dart`). The tick order
is the build order.

## 1. Spec and generated data
- [ ] `scripts/generate.py`: a `generate_<lang>(counties)` function that writes the county table
      into the package, with header "AUTO-GENERATED from spec/counties.json by scripts/generate.py.
      Do not edit by hand." (or the language's own convention, such as Go's "Code generated ... DO NOT EDIT.").
      Escape non-ASCII as `\u` sequences when the language allows it, so the file stays ASCII.
- [ ] If the language cannot read JSON without a dependency: `generate_<lang>_vectors()` that turns
      `spec/test-vectors.json` into source code. Ideally emit one test per vector, so the
      runner reports 42 tests.
- [ ] Call both from `main()`. Run `python scripts/generate.py` twice: the second run must change nothing,
      and neither must the language's formatter.

## 2. The package: `packages/<lang>/`
- [ ] Public API with the same surface as the others (names in the language's case):
      `validate` / `isValid` / `parse` (`*_at` or an optional reference date), `computeControlDigit`,
      `getCounty`, `counties`, `CONTROL_KEY`, `generate` with sex, birthDate, minAge, maxAge (default 0-100),
      county, resident, sequence, referenceDate and a seedable random source.
- [ ] The 11 error codes and messages, word for word. Copy them from `ERRORS` in
      `.claude/skills/fix-across-languages/scripts/check_parity.py`.
- [ ] Check order exactly as in `fix-across-languages/references/package-map.md`.
- [ ] Generator rules:
      - random dates that do not fit are redrawn, up to 1000 attempts;
      - an explicit birth date that does not fit gives a clear error, with "would read back as" for residents;
      - the safety net validates the CNP before returning it;
      - county 70 is never chosen at random;
      - sectors 47/48 are used only for births up to 1979-08-03.
- [ ] Package manifest with: name `romanian-cnp-validator` (or the convention), version, description,
      MIT license, author "Andrei-Florin Opriș", the repository URL, and keywords.
- [ ] `packages/<lang>/README.md`: install, 4-line example, link to the main README, license line.
      Copy the shape of `packages/rust/README.md`.
- [ ] `packages/<lang>/LICENSE`: a copy of the root LICENSE.
- [ ] Build output added to `.gitignore`.

## 3. Tests
- [ ] 42 shared-vector tests (one per vector, reading the spec or the generated file).
- [ ] 39 api tests, mirrored from `packages/python/tests/test_api.py`, with the header comment
      "Mirrors ... one-to-one: keep the files in sync".
- [ ] Strictest linter / type checker / formatter of the ecosystem, warnings as errors.

## 4. Playground: `examples/<lang>/`
- [ ] Commands: no args gives the interactive menu (5 items + q, defaults 0 and 100 for ages, 5 for "How many",
      asked once); `validate CNP...`; `generate --sex= --birth-date= --min-age= --max-age= --county=
      --resident --count= --seed= --date=`; `test vectors [-v]`; `test mine [FILE] [--date=] [-v]`;
      `test stress [--count=] [--seed=]`.
- [ ] Output format identical to the other playgrounds (`PASS  <input padded to 15> <name>`,
      summary `PASS: all N tests passed.` / `FAIL: x of N tests failed.`); exit code 1 on failure, 2 for usage.
- [ ] `my_tests.txt`: copy another language's file and change only the two header lines.
- [ ] Prints UTF-8 county names correctly on Windows (set the console code page if needed).
- [ ] Try the menu with only Enter pressed: it must generate 5 valid CNPs aged 0-100.

## 5. Cross-check
- [ ] Runner `scripts/cross-check/<runner>`: `validate CORPUS DATE` prints
      `cnp|OK|sex|YYYY-MM-DD|age|centuryInferred 0/1|resident 0/1|county|sequence|control` or `cnp|CODE`
      per line, LF only; `generate COUNT DATE` prints valid CNPs with the option pattern the other runners use
      (k % 2 sex, k % 40 min age, k % 5 county, k % 3 resident).
- [ ] `scripts/cross-check/run.sh`: tool variable with an override (`FOO="${FOO:-foo}"`), build step,
      `run()` case, the language in the three `for L in ...` lists and the comparison list, header comment.
- [ ] Run it: `javascript == <lang>` on all 3 reference dates, oracle 0 mismatches.

## 6. CI: `.github/workflows/ci.yml`
- [ ] Job `<lang>:` with the minimum supported version and the latest, and Windows if relevant: lint,
      test, then the playground's `test vectors`, `test mine --date=2026-12-01` and `test stress --count=2000 --seed=1`.
- [ ] Add the toolchain setup to the `cross-check` job and update its step name (language list, input count).

## 7. README (with the update-readme skill)
- [ ] "What's in it" language table row.
- [ ] Install: one command / snippet.
- [ ] The platform bullet under Install, plus the naming-convention bullet.
- [ ] "Try it in 30 seconds" table row, and the language in the "terminal playgrounds (...)" sentence.
- [ ] `## Usage: <Lang>` section (validate, parse, generate, reference date, extras), then
      `### Try it in your terminal (<Lang> playground)`. Run every example and paste the real outputs.
- [ ] Project structure tree: `packages/<lang>/` and `examples/<lang>/` lines.
- [ ] Cross-check section: the language in the list of step 3.
- [ ] Contributing: the language's test command.

## 8. Verification
- [ ] `check_parity.py`: add the language to `LANGUAGES` and confirm it passes.
- [ ] `verify_all.sh`: add the language's steps (tests, linter, playground) and the tool to the cross-check call.
- [ ] Full run of `verify_all.sh` green.
- [ ] Memory / notes: where the toolchain lives and any platform quirk you hit.
