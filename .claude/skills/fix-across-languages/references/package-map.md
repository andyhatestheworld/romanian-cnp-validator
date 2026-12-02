# Package map

Where each language keeps its logic, its tests and its generated files. The analysis
order inside every `analyze`/`parse` function is the same in all nine packages:

1. not a string
2. length 13
3. digits only
4. resolve the reference date
5. S = 9 means NIF
6. S = 0
7. year (residents: century inferred)
8. real date
9. not in the future
10. county known
11. county valid for the date
12. sequence not 000
13. control digit

Keep it that way. `docs/algorithm.md` shows this order in pseudocode, and `check_parity.py` fails if the two disagree.

| Language | Validation / parsing | Generator | Mirrored api tests | Generated (never edit) |
|---|---|---|---|---|
| JavaScript/TS | `packages/javascript/src/cnp.ts` | `src/generate.ts` | `test/api.test.ts` | `src/data/counties.ts`, `dist/` (built, committed) |
| Python | `packages/python/src/romanian_cnp_validator/_cnp.py` | `_generate.py` | `tests/test_api.py` | `_counties.py` |
| PHP | `packages/php/src/Cnp.php` (+ `CnpError.php`) | same file, `generate()` | `tests/ApiTest.php` | `src/CountyTable.php` |
| C / C++ | `packages/c/src/cnp.c` (C++ wrapper: `include/romanian_cnp/cnp.hpp`) | `cnp.c`, `cnp_generate()` | `tests/test_cpp.cpp` (+ C-only `tests/test_c.c`) | `src/cnp_counties.c`, `tests/test_vectors.inc` |
| C# | `packages/csharp/src/RomanianCnpValidator/Cnp.cs` (+ `Types.cs`) | `Cnp.cs`, `Generate()` | `tests/RomanianCnpValidator.Tests/ApiTest.cs` | `CountyTable.g.cs` |
| Java | `packages/java/src/main/java/io/github/andyhatestheworld/cnp/Cnp.java` (+ `CnpError.java`) | `Cnp.java`, `generate()` | `src/test/java/.../ApiTest.java` | `CountyTable.java`, `src/test/.../TestVectors.java` |
| Go | `packages/go/cnp.go` (+ `types.go`) | `generate.go` | `api_test.go` | `counties_gen.go` |
| Rust | `packages/rust/src/lib.rs` (+ `date.rs`) | `src/generate.rs` | `tests/api.rs` | `src/counties.rs`, `tests/common/vectors.rs`, `tests/vectors.rs` |
| Swift | `packages/swift/Sources/RomanianCnpValidator/Cnp.swift` (+ `Types.swift`) | `Generate.swift` | `Tests/RomanianCnpValidatorTests/ApiTests.swift` | `Counties.swift`, `Tests/.../VectorsTests.swift` |

Other places that repeat behaviour and must change with it:

- `scripts/cross-check/oracle.py`: an independent re-implementation, written from the README rules.
- `scripts/cross-check/run_*` and `scripts/cross-check/*/`: one runner per language, with output format
  `cnp|OK|sex|birth|age|centuryInferred|resident|county|sequence|control` or `cnp|ERROR_CODE`.
- `examples/<lang>/`: playgrounds. Same commands everywhere (`validate`, `generate`,
  `test vectors|mine|stress`), same menu defaults (ages 0-100), and identical test lines
  in every `my_tests.txt`.
- `spec/test-vectors.json`, `spec/counties.json`: the single source of truth.

Generator rules shared by all packages:
- **Random dates.** A random date that a county or the resident rule cannot use is drawn again,
  up to 1000 attempts. An explicit `birthDate` is refused with a message.
- **Resident read-back.** For residents, the error says "would read back as YYYY-MM-DD".
- **Safety net.** Every generated CNP is validated before it is returned.

Platform notes: each language keeps a few deliberate differences in its api tests.
Malformed date strings exist only where the reference date is a string. Typed languages
test a related case instead and say so in a comment. Keep those comments when you edit
the tests.
