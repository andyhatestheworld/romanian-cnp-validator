#!/usr/bin/env python3
"""Generate per-language data files from spec/counties.json.

spec/counties.json is the single source of truth for county codes (JJ).
Never edit the generated files by hand: edit the spec and run

    python scripts/generate.py

Requires Python 3.11+, standard library only.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "spec" / "counties.json"
HEADER = "AUTO-GENERATED from spec/counties.json by scripts/generate.py. Do not edit by hand."


def load_counties() -> list[dict]:
    with SPEC.open(encoding="utf-8") as f:
        return json.load(f)["counties"]


def js_value(value) -> str:
    return "null" if value is None else json.dumps(value, ensure_ascii=False)


def generate_typescript(counties: list[dict]) -> None:
    out = ROOT / "packages" / "javascript" / "src" / "data" / "counties.ts"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"// {HEADER}",
        "",
        "import type { County } from '../types.js';",
        "",
        "export const COUNTIES: readonly County[] = Object.freeze([",
    ]
    for c in counties:
        lines.append(
            "  Object.freeze({ "
            f"code: {js_value(c['code'])}, "
            f"name: {js_value(c['name'])}, "
            f"iso3166_2: {js_value(c['iso3166_2'])}, "
            f"type: {js_value(c['type'])}, "
            f"validUntil: {js_value(c['validUntil'])} }}),"
        )
    lines += ["]);", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def main() -> None:
    counties = load_counties()
    codes = [c["code"] for c in counties]
    if len(codes) != len(set(codes)):
        raise SystemExit("duplicate county code in spec/counties.json")
    generate_typescript(counties)
    generate_python(counties)
    generate_php(counties)
    generate_c(counties)
    generate_c_vectors()
    generate_csharp(counties)
    generate_java(counties)
    generate_java_vectors()
    generate_go(counties)
    generate_rust(counties)
    generate_rust_vectors()
    generate_swift(counties)
    generate_swift_vectors()
    generate_playground_vectors()


def swift_str(value: str) -> str:
    """A Swift string literal; non-ASCII characters become \\u{...} escapes."""
    body = value.replace("\\", "\\\\").replace('"', '\\"')
    return '"' + "".join(c if ord(c) < 0x80 else f"\\u{{{ord(c):x}}}" for c in body) + '"'


def generate_swift(counties: list[dict]) -> None:
    out = ROOT / "packages" / "swift" / "Sources" / "RomanianCnpValidator" / "Counties.swift"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"// {HEADER}", "", "let countyTable: [County] = ["]
    for c in counties:
        until = c["validUntil"]
        until_sw = "nil" if until is None else "CnpDate(unchecked: {}, {}, {})".format(*(int(p) for p in until.split("-")))
        iso = "nil" if c["iso3166_2"] is None else swift_str(c["iso3166_2"])
        lines.append(
            f"    County(code: {swift_str(c['code'])}, name: {swift_str(c['name'])}, iso3166_2: {iso}, "
            f"type: .{c['type']}, validUntil: {until_sw}),"
        )
    lines += ["]", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_swift_vectors() -> None:
    """spec/test-vectors.json as XCTest cases, one test per vector, so the tests need no JSON parsing."""
    data = json.loads((ROOT / "spec" / "test-vectors.json").read_text(encoding="utf-8"))
    out = ROOT / "packages" / "swift" / "Tests" / "RomanianCnpValidatorTests" / "VectorsTests.swift"
    out.parent.mkdir(parents=True, exist_ok=True)
    y, m, d = (int(p) for p in data["referenceDate"].split("-"))
    lines = [
        f"// {HEADER.replace('counties.json', 'test-vectors.json')}",
        "// Runs the shared test vectors, one test per case.",
        "",
        "import XCTest",
        "@testable import RomanianCnpValidator",
        "",
        "final class VectorsTests: XCTestCase {",
        f"    private let reference = CnpDate(year: {y}, month: {m}, day: {d})!",
        "",
        "    private func checkValid(_ cnp: String, _ description: String, sex: Sex, birth: String, centuryInferred: Bool,",
        "                            resident: Bool, county: String, sequence: Int) throws {",
        "        XCTAssertNil(Cnp.validationError(cnp, at: reference), description)",
        "        XCTAssertTrue(Cnp.isValid(cnp, at: reference))",
        "        let info = try Cnp.parse(cnp, at: reference)",
        "        XCTAssertEqual(info.sex, sex, description)",
        "        XCTAssertEqual(info.birthDate.description, birth, description)",
        "        XCTAssertEqual(info.centuryInferred, centuryInferred, description)",
        "        XCTAssertEqual(info.resident, resident, description)",
        "        XCTAssertEqual(info.county.code, county, description)",
        "        XCTAssertEqual(info.sequence, sequence, description)",
        "    }",
        "",
        "    private func checkInvalid(_ cnp: String, _ description: String, error: String) {",
        "        XCTAssertEqual(Cnp.validationError(cnp, at: reference)?.code, error, description)",
        "        XCTAssertFalse(Cnp.isValid(cnp, at: reference))",
        "        XCTAssertThrowsError(try Cnp.parse(cnp, at: reference))",
        "    }",
    ]
    for i, v in enumerate(data["valid"]):
        e = v["expected"]
        lines += [
            "",
            f"    func testValid{i:02}() throws {{",
            f"        try checkValid({swift_str(v['cnp'])}, {swift_str(v['description'])}, sex: .{e['sex']}, "
            f"birth: {swift_str(e['birthDate'])},",
            f"                       centuryInferred: {str(e['centuryInferred']).lower()}, "
            f"resident: {str(e['resident']).lower()}, county: {swift_str(e['countyCode'])}, sequence: {e['sequence']})",
            "    }",
        ]
    for i, v in enumerate(data["invalid"]):
        lines += [
            "",
            f"    func testInvalid{i:02}() {{",
            f"        checkInvalid({swift_str(v['cnp'])}, {swift_str(v['description'])}, error: {swift_str(v['error'])})",
            "    }",
        ]
    lines += ["}", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def rust_str(value: str) -> str:
    """A Rust string literal; json.dumps escapes are valid Rust escapes except \\uXXXX."""
    body = json.dumps(value, ensure_ascii=False)[1:-1]
    return '"' + "".join(c if ord(c) < 0x80 else f"\\u{{{ord(c):x}}}" for c in body) + '"'


def generate_rust(counties: list[dict]) -> None:
    out = ROOT / "packages" / "rust" / "src" / "counties.rs"
    out.parent.mkdir(parents=True, exist_ok=True)
    kind = {"county": "County", "municipality": "Municipality", "sector": "Sector", "national": "National"}
    lines = [
        f"// {HEADER}",
        "",
        "use crate::{County, CountyType, Date};",
        "",
        "#[rustfmt::skip]",
        "pub(crate) static COUNTIES: [County; %d] = [" % len(counties),
    ]
    for c in counties:
        until = c["validUntil"]
        until_rs = "None" if until is None else "Some(Date {{ year: {}, month: {}, day: {} }})".format(
            *(int(p) for p in until.split("-")))
        iso = "None" if c["iso3166_2"] is None else f"Some({rust_str(c['iso3166_2'])})"
        lines += [
            "    County {",
            f"        code: {rust_str(c['code'])},",
            f"        name: {rust_str(c['name'])},",
            f"        iso3166_2: {iso},",
            f"        county_type: CountyType::{kind[c['type']]},",
            f"        valid_until: {until_rs},",
            "    },",
        ]
    lines += ["];", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_rust_vectors() -> None:
    """spec/test-vectors.json as Rust code, so the tests need no JSON crate."""
    data = json.loads((ROOT / "spec" / "test-vectors.json").read_text(encoding="utf-8"))
    out = ROOT / "packages" / "rust" / "tests" / "common" / "vectors.rs"
    out.parent.mkdir(parents=True, exist_ok=True)
    y, m, d = (int(p) for p in data["referenceDate"].split("-"))
    lines = [
        f"// {HEADER.replace('counties.json', 'test-vectors.json')}",
        "",
        "#![allow(dead_code)]",
        "",
        "use romanian_cnp_validator::{Date, Sex};",
        "",
        "pub struct Valid {",
        "    pub cnp: &'static str,",
        "    pub description: &'static str,",
        "    pub sex: Sex,",
        "    pub birth_date: Date,",
        "    pub century_inferred: bool,",
        "    pub resident: bool,",
        "    pub county_code: &'static str,",
        "    pub sequence: u16,",
        "}",
        "",
        "pub struct Invalid {",
        "    pub cnp: &'static str,",
        "    pub description: &'static str,",
        "    pub error: &'static str,",
        "}",
        "",
        "#[rustfmt::skip]",
        f"pub const REFERENCE_DATE: Date = Date {{ year: {y}, month: {m}, day: {d} }};",
        "",
        "#[rustfmt::skip]",
        "pub const VALID: &[Valid] = &[",
    ]
    for v in data["valid"]:
        e = v["expected"]
        by, bm, bd = (int(p) for p in e["birthDate"].split("-"))
        lines += [
            "    Valid {",
            f"        cnp: {rust_str(v['cnp'])},",
            f"        description: {rust_str(v['description'])},",
            f"        sex: Sex::{e['sex'].capitalize()},",
            f"        birth_date: Date {{ year: {by}, month: {bm}, day: {bd} }},",
            f"        century_inferred: {str(e['centuryInferred']).lower()},",
            f"        resident: {str(e['resident']).lower()},",
            f"        county_code: {rust_str(e['countyCode'])},",
            f"        sequence: {e['sequence']},",
            "    },",
        ]
    lines += ["];", "", "#[rustfmt::skip]", "pub const INVALID: &[Invalid] = &["]
    for v in data["invalid"]:
        lines += [
            "    Invalid {",
            f"        cnp: {rust_str(v['cnp'])},",
            f"        description: {rust_str(v['description'])},",
            f"        error: {rust_str(v['error'])},",
            "    },",
        ]
    lines += ["];", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")

    # One #[test] per vector, so `cargo test` reports each case like the other languages do.
    runner = ROOT / "packages" / "rust" / "tests" / "vectors.rs"
    tests = [
        f"// {HEADER.replace('counties.json', 'test-vectors.json')}",
        "//! Runs the shared test vectors (spec/test-vectors.json), one test per case.",
        "#![allow(missing_docs)]",
        "",
        "mod common;",
        "",
        "use common::vectors::{Invalid, Valid, INVALID, REFERENCE_DATE, VALID};",
        "use romanian_cnp_validator as cnp;",
        "",
        "#[rustfmt::skip]",
        "fn check_valid(v: &Valid) {",
        "    assert_eq!(cnp::validate_at(v.cnp, REFERENCE_DATE), Ok(()), \"{}\", v.description);",
        "    assert!(cnp::is_valid_at(v.cnp, REFERENCE_DATE));",
        "    let i = cnp::parse_at(v.cnp, REFERENCE_DATE).unwrap();",
        "    assert_eq!(",
        "        (i.sex, i.birth_date, i.century_inferred, i.resident, i.county.code, i.sequence),",
        "        (v.sex, v.birth_date, v.century_inferred, v.resident, v.county_code, v.sequence),",
        "        \"{}\",",
        "        v.description",
        "    );",
        "}",
        "",
        "#[rustfmt::skip]",
        "fn check_invalid(v: &Invalid) {",
        "    let err = cnp::validate_at(v.cnp, REFERENCE_DATE).expect_err(v.description);",
        "    assert_eq!(err.code(), v.error, \"{}\", v.description);",
        "    assert!(!cnp::is_valid_at(v.cnp, REFERENCE_DATE));",
        "    assert!(cnp::parse_at(v.cnp, REFERENCE_DATE).is_err());",
        "}",
    ]
    for i in range(len(data["valid"])):
        tests += ["", "#[test]", f"fn valid_{i:02}() {{", f"    check_valid(&VALID[{i}]);", "}"]
    for i in range(len(data["invalid"])):
        tests += ["", "#[test]", f"fn invalid_{i:02}() {{", f"    check_invalid(&INVALID[{i}]);", "}"]
    tests.append("")
    runner.write_text("\n".join(tests), encoding="utf-8", newline="\n")
    print(f"wrote {runner.relative_to(ROOT)}")


def generate_go(counties: list[dict]) -> None:
    out = ROOT / "packages" / "go" / "counties_gen.go"
    out.parent.mkdir(parents=True, exist_ok=True)
    kind = {"county": "TypeCounty", "municipality": "TypeMunicipality", "sector": "TypeSector", "national": "TypeNational"}
    lines = [
        f"// Code generated by scripts/generate.py from spec/counties.json. DO NOT EDIT.",
        "",
        "package cnp",
        "",
        "import \"time\"",
        "",
        "var counties = []County{",
    ]
    for c in counties:
        until = c["validUntil"]
        until_go = "time.Time{}" if until is None else "time.Date({}, {}, {}, 0, 0, 0, 0, time.UTC)".format(
            *(int(p) for p in until.split("-")))
        iso = c["iso3166_2"] or ""
        lines.append(
            f"\t{{Code: {json.dumps(c['code'])}, Name: {json.dumps(c['name'], ensure_ascii=True)}, "
            f"ISO3166_2: {json.dumps(iso)}, Type: {kind[c['type']]}, ValidUntil: {until_go}}},"
        )
    lines += ["}", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_java_vectors() -> None:
    """spec/test-vectors.json as a Java class, so the tests need no JSON library."""
    data = json.loads((ROOT / "spec" / "test-vectors.json").read_text(encoding="utf-8"))
    out = (ROOT / "packages" / "java" / "src" / "test" / "java" / "io" / "github" / "andyhatestheworld"
           / "cnp" / "TestVectors.java")
    out.parent.mkdir(parents=True, exist_ok=True)

    def js(value) -> str:
        return json.dumps(value, ensure_ascii=True)  # a JSON string literal is a valid Java string literal here

    y, m, d = (int(p) for p in data["referenceDate"].split("-"))
    lines = [
        f"// {HEADER.replace('counties.json', 'test-vectors.json')}",
        "package io.github.andyhatestheworld.cnp;",
        "",
        "import java.time.LocalDate;",
        "import java.util.List;",
        "",
        "final class TestVectors {",
        "    record Valid(String cnp, String description, Sex sex, LocalDate birthDate, boolean centuryInferred,",
        "                 boolean resident, String countyCode, int sequence) {",
        "    }",
        "",
        "    record Invalid(String cnp, String description, CnpError error) {",
        "    }",
        "",
        f"    static final LocalDate REFERENCE_DATE = LocalDate.of({y}, {m}, {d});",
        "",
        "    static final List<Valid> VALID = List.of(",
    ]
    rows = []
    for v in data["valid"]:
        e = v["expected"]
        by, bm, bd = (int(p) for p in e["birthDate"].split("-"))
        rows.append(
            f"        new Valid({js(v['cnp'])}, {js(v['description'])}, Sex.{e['sex'].upper()}, "
            f"LocalDate.of({by}, {bm}, {bd}), {str(e['centuryInferred']).lower()}, {str(e['resident']).lower()}, "
            f"{js(e['countyCode'])}, {e['sequence']})"
        )
    lines.append(",\n".join(rows))
    lines += ["    );", "", "    static final List<Invalid> INVALID = List.of("]
    lines.append(",\n".join(
        f"        new Invalid({js(v['cnp'])}, {js(v['description'])}, CnpError.{v['error']})" for v in data["invalid"]
    ))
    lines += ["    );", "", "    private TestVectors() {", "    }", "}", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_java(counties: list[dict]) -> None:
    out = (ROOT / "packages" / "java" / "src" / "main" / "java" / "io" / "github" / "andyhatestheworld"
           / "cnp" / "CountyTable.java")
    out.parent.mkdir(parents=True, exist_ok=True)
    enum_case = {"county": "COUNTY", "municipality": "MUNICIPALITY", "sector": "SECTOR", "national": "NATIONAL"}

    def java_str(value) -> str:
        if value is None:
            return "null"
        # \\uXXXX escapes keep the source plain ASCII whatever the compiler's encoding.
        body = "".join(ch if 0x20 <= ord(ch) < 0x7F and ch not in '"\\' else
                       ("\\" + ch if ch in '"\\' else f"\\u{ord(ch):04x}") for ch in value)
        return f'"{body}"'

    lines = [
        f"// {HEADER}",
        "package io.github.andyhatestheworld.cnp;",
        "",
        "import java.time.LocalDate;",
        "import java.util.List;",
        "",
        "final class CountyTable {",
        "    static final List<County> ALL = List.of(",
    ]
    for i, c in enumerate(counties):
        until = c["validUntil"]
        until_java = "null" if until is None else "LocalDate.of({}, {}, {})".format(*(int(p) for p in until.split("-")))
        sep = "," if i < len(counties) - 1 else ""
        lines.append(
            f"        new County({java_str(c['code'])}, {java_str(c['name'])}, {java_str(c['iso3166_2'])}, "
            f"CountyType.{enum_case[c['type']]}, {until_java}){sep}"
        )
    lines += ["    );", "", "    private CountyTable() {", "    }", "}", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_csharp(counties: list[dict]) -> None:
    out = ROOT / "packages" / "csharp" / "src" / "RomanianCnpValidator" / "CountyTable.g.cs"
    out.parent.mkdir(parents=True, exist_ok=True)
    enum_case = {"county": "County", "municipality": "Municipality", "sector": "Sector", "national": "National"}

    def cs_str(value) -> str:
        return "null" if value is None else '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'

    lines = [
        f"// <auto-generated>{HEADER}</auto-generated>",
        "",
        "using System;",
        "using System.Collections.Generic;",
        "",
        "namespace RomanianCnpValidator",
        "{",
        "    internal static class CountyTable",
        "    {",
        "        internal static readonly IReadOnlyList<County> All = Array.AsReadOnly(new[]",
        "        {",
    ]
    for c in counties:
        until = c["validUntil"]
        until_cs = "null" if until is None else "new DateTime({}, {}, {})".format(*(int(p) for p in until.split("-")))
        lines.append(
            f"            new County({cs_str(c['code'])}, {cs_str(c['name'])}, {cs_str(c['iso3166_2'])}, "
            f"CountyType.{enum_case[c['type']]}, {until_cs}),"
        )
    lines += ["        });", "    }", "}", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def c_str(value) -> str:
    """A C string literal; non-ASCII characters become UTF-8 byte escapes so
    the generated file is plain ASCII and compiles with any source charset."""
    if value is None:
        return "NULL"
    out = ""
    after_hex = False
    for byte in value.encode("utf-8"):
        ch = chr(byte)
        if 0x20 <= byte < 0x7F and ch not in '"\\':
            if after_hex and ch in "0123456789abcdefABCDEF":
                out += '""'  # end the string piece so the hex escape does not swallow this character
            out += ch
            after_hex = False
        elif ch in '"\\':
            out += "\\" + ch
            after_hex = False
        else:
            out += f"\\x{byte:02x}"
            after_hex = True
    return '"' + out + '"'


def generate_c(counties: list[dict]) -> None:
    out = ROOT / "packages" / "c" / "src" / "cnp_counties.c"
    out.parent.mkdir(parents=True, exist_ok=True)
    enum_case = {
        "county": "CNP_COUNTY_TYPE_COUNTY",
        "municipality": "CNP_COUNTY_TYPE_MUNICIPALITY",
        "sector": "CNP_COUNTY_TYPE_SECTOR",
        "national": "CNP_COUNTY_TYPE_NATIONAL",
    }
    lines = [
        f"/* {HEADER} */",
        "",
        '#include "romanian_cnp/cnp.h"',
        "",
        "const cnp_county cnp_internal_counties[] = {",
    ]
    for c in counties:
        until = c["validUntil"]
        until_c = "{0, 0, 0}" if until is None else "{%d, %d, %d}" % tuple(int(p) for p in until.split("-"))
        lines.append(
            f"    {{{c_str(c['code'])}, {c_str(c['name'])}, {c_str(c['iso3166_2'])}, "
            f"{enum_case[c['type']]}, {until_c}}},"
        )
    lines += [
        "};",
        "",
        "const size_t cnp_internal_county_count = sizeof cnp_internal_counties / sizeof cnp_internal_counties[0];",
        "",
    ]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_c_vectors() -> None:
    """spec/test-vectors.json as a C/C++ include, so the tests need no JSON library."""
    data = json.loads((ROOT / "spec" / "test-vectors.json").read_text(encoding="utf-8"))
    out = ROOT / "packages" / "c" / "tests" / "test_vectors.inc"
    out.parent.mkdir(parents=True, exist_ok=True)
    y, m, d = (int(p) for p in data["referenceDate"].split("-"))
    lines = [
        f"/* {HEADER.replace('counties.json', 'test-vectors.json')} */",
        "/* Include after defining struct valid_vector and struct invalid_vector (see test_vectors.h). */",
        "",
        f"static const cnp_date VECTORS_REFERENCE_DATE = {{{y}, {m}, {d}}};",
        "",
        "static const struct valid_vector VALID_VECTORS[] = {",
    ]
    for v in data["valid"]:
        e = v["expected"]
        by, bm, bd = (int(p) for p in e["birthDate"].split("-"))
        sex = "CNP_SEX_MALE" if e["sex"] == "male" else "CNP_SEX_FEMALE"
        lines.append(
            f"    {{{c_str(v['cnp'])}, {c_str(v['description'])}, {sex}, {{{by}, {bm}, {bd}}}, "
            f"{str(e['centuryInferred']).lower()}, {str(e['resident']).lower()}, {c_str(e['countyCode'])}, {e['sequence']}}},"
        )
    lines += ["};", "", "static const struct invalid_vector INVALID_VECTORS[] = {"]
    for v in data["invalid"]:
        lines.append(f"    {{{c_str(v['cnp'])}, {c_str(v['description'])}, {c_str(v['error'])}}},")
    lines += ["};", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_php(counties: list[dict]) -> None:
    out = ROOT / "packages" / "php" / "src" / "CountyTable.php"
    out.parent.mkdir(parents=True, exist_ok=True)
    enum_case = {"county": "County", "municipality": "Municipality", "sector": "Sector", "national": "National"}

    def php_str(value) -> str:
        if value is None:
            return "null"
        return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"

    lines = [
        "<?php",
        "",
        f"// {HEADER}",
        "",
        "declare(strict_types=1);",
        "",
        "namespace RomanianCnpValidator;",
        "",
        "/** @internal */",
        "final class CountyTable",
        "{",
        "    /** @var list<County>|null */",
        "    private static ?array $counties = null;",
        "",
        "    /** @return list<County> */",
        "    public static function all(): array",
        "    {",
        "        return self::$counties ??= [",
    ]
    for c in counties:
        until = "null" if c["validUntil"] is None else f"Dates::parse({php_str(c['validUntil'])})"
        lines.append(
            f"            new County({php_str(c['code'])}, {php_str(c['name'])}, {php_str(c['iso3166_2'])}, "
            f"CountyType::{enum_case[c['type']]}, {until}),"
        )
    lines += ["        ];", "    }", "}", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_python(counties: list[dict]) -> None:
    out = ROOT / "packages" / "python" / "src" / "romanian_cnp_validator" / "_counties.py"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# {HEADER}",
        "",
        "from __future__ import annotations",
        "",
        "from datetime import date",
        "",
        "from ._types import County",
        "",
        "COUNTIES: tuple[County, ...] = (",
    ]
    for c in counties:
        until = c["validUntil"]
        until_py = "None" if until is None else "date({}, {}, {})".format(*(int(p) for p in until.split("-")))
        lines.append(
            "    County("
            f"code={c['code']!r}, "
            f"name={c['name']!r}, "
            f"iso3166_2={c['iso3166_2']!r}, "
            f"type={c['type']!r}, "
            f"valid_until={until_py}),"
        )
    lines += [")", ""]
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")


def generate_playground_vectors() -> None:
    """Expose spec/test-vectors.json as a script, because browsers block
    fetch() of local files opened with file://."""
    src = ROOT / "spec" / "test-vectors.json"
    out = ROOT / "examples" / "javascript" / "test-vectors.js"
    data = json.loads(src.read_text(encoding="utf-8"))
    body = json.dumps(data, ensure_ascii=True, indent=2)
    out.write_text(
        f"// AUTO-GENERATED from spec/test-vectors.json by scripts/generate.py. Do not edit by hand.\n"
        f"window.CNP_TEST_VECTORS = {body};\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
