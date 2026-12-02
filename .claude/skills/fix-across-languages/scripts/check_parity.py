#!/usr/bin/env python3
"""Checks that the language packages of romanian-cnp-validator stay in step.

Static checks, no toolchains needed (Python 3.11+, standard library only):

1. every package contains the 11 shared error codes and their exact messages;
2. every package contains the control key 279146358279;
3. every language has its full set of files: sources, api tests, playground,
   my_tests.txt, cross-check runner, CI job, README sections, package README
   and LICENSE;
4. the test lines of every my_tests.txt are identical (only the header differs).

Run from anywhere:  python .claude/skills/fix-across-languages/scripts/check_parity.py
Exit code 1 and a list of problems when something is out of step.
To add a language, add an entry to LANGUAGES below.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

# The reference: what every package must say, word for word.
ERRORS = {
    "NOT_A_STRING": "A CNP must be passed as a string.",
    "INVALID_LENGTH": "A CNP has exactly 13 digits.",
    "NON_DIGIT": "A CNP contains only the digits 0-9 (no spaces or separators).",
    "INVALID_SEX_DIGIT": "The first digit (S) must be between 1 and 8.",
    "NIF_NOT_CNP": "A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP.",
    "INVALID_DATE": "Digits 2-7 (YYMMDD) are not a real calendar date.",
    "FUTURE_DATE": "The birth date is in the future.",
    "INVALID_COUNTY": "Digits 8-9 (JJ) are not a known county code.",
    "COUNTY_NOT_VALID_FOR_DATE": "This county code was no longer in use on the encoded birth date.",
    "INVALID_SEQUENCE": "Digits 10-12 (NNN) must be between 001 and 999.",
    "INVALID_CONTROL_DIGIT": "The control digit (last digit) does not match.",
}
CONTROL_KEY = "279146358279"

# The order in which analyze/parse runs its checks, in every package. docs/algorithm.md
# shows it in pseudocode between <!-- check-order:start --> and <!-- check-order:end -->.
CHECK_ORDER = [
    "NOT_A_STRING", "INVALID_LENGTH", "NON_DIGIT", "NIF_NOT_CNP", "INVALID_SEX_DIGIT",
    "INVALID_DATE", "FUTURE_DATE", "INVALID_COUNTY", "COUNTY_NOT_VALID_FOR_DATE",
    "INVALID_SEQUENCE", "INVALID_CONTROL_DIGIT",
]
ALGORITHM_DOC = "docs/algorithm.md"

# Per language: where the library sources live, and the files every language must have.
# "readme" is the README heading of its usage section; "ci" is the job id in ci.yml.
LANGUAGES = {
    "JavaScript": {
        "src": ["packages/javascript/src"],
        "files": ["packages/javascript/test/api.test.ts", "packages/javascript/README.md",
                  "examples/javascript/playground.html", "scripts/cross-check/run_js.mjs"],
        "my_tests": None,  # the browser playground keeps its examples inside playground.html
        "ci": "javascript", "readme": "## Usage: JavaScript / TypeScript",
    },
    "Python": {
        "src": ["packages/python/src"],
        "files": ["packages/python/tests/test_api.py", "packages/python/README.md", "packages/python/LICENSE",
                  "examples/python/playground.py", "scripts/cross-check/run_py.py"],
        "my_tests": "examples/python/my_tests.txt",
        "ci": "python", "readme": "## Usage: Python",
    },
    "PHP": {
        "src": ["packages/php/src"],
        "files": ["packages/php/tests/ApiTest.php", "examples/php/playground.php", "scripts/cross-check/run_php.php"],
        "my_tests": "examples/php/my_tests.txt",
        "ci": "php", "readme": "## Usage: PHP",
    },
    "C/C++": {
        "src": ["packages/c/src", "packages/c/include"],
        "files": ["packages/c/tests/test_cpp.cpp", "packages/c/README.md", "packages/c/LICENSE",
                  "examples/c/playground.cpp", "scripts/cross-check/run_c.c"],
        "my_tests": "examples/c/my_tests.txt",
        "ci": "c-cpp", "readme": "## Usage: C / C++",
    },
    "C#": {
        "src": ["packages/csharp/src"],
        "files": ["packages/csharp/tests/RomanianCnpValidator.Tests/ApiTest.cs", "packages/csharp/README.md",
                  "packages/csharp/LICENSE", "examples/csharp/Program.cs", "scripts/cross-check/csharp/Program.cs"],
        "my_tests": "examples/csharp/my_tests.txt",
        "ci": "csharp", "readme": "## Usage: C# / .NET",
    },
    "Java": {
        "src": ["packages/java/src/main"],
        "files": ["packages/java/src/test/java/io/github/andyhatestheworld/cnp/ApiTest.java", "packages/java/README.md",
                  "packages/java/LICENSE", "examples/java/Playground.java", "scripts/cross-check/RunJava.java"],
        "my_tests": "examples/java/my_tests.txt",
        "ci": "java", "readme": "## Usage: Java / Kotlin",
    },
    "Go": {
        "src": ["packages/go"],
        "src_exclude": "_test.go",
        "files": ["packages/go/api_test.go", "packages/go/README.md", "packages/go/LICENSE",
                  "examples/go/main.go", "scripts/cross-check/go/main.go"],
        "my_tests": "examples/go/my_tests.txt",
        "ci": "go", "readme": "## Usage: Go",
    },
    "Rust": {
        "src": ["packages/rust/src"],
        "files": ["packages/rust/tests/api.rs", "packages/rust/README.md", "packages/rust/LICENSE",
                  "examples/rust/main.rs", "scripts/cross-check/rust/main.rs"],
        "my_tests": "examples/rust/my_tests.txt",
        "ci": "rust", "readme": "## Usage: Rust",
    },
    "Swift": {
        "src": ["packages/swift/Sources"],
        "files": ["packages/swift/Tests/RomanianCnpValidatorTests/ApiTests.swift", "packages/swift/README.md",
                  "packages/swift/LICENSE", "examples/swift/main.swift", "scripts/cross-check/swift/main.swift"],
        "my_tests": "examples/swift/my_tests.txt",
        "ci": "swift", "readme": "## Usage: Swift",
    },
}

SOURCE_SUFFIXES = {".ts", ".py", ".php", ".c", ".h", ".hpp", ".cs", ".java", ".go", ".rs", ".swift"}


def source_text(lang: dict) -> str:
    parts = []
    for folder in lang["src"]:
        for path in sorted((ROOT / folder).rglob("*")):
            if path.suffix not in SOURCE_SUFFIXES or not path.is_file():
                continue
            if lang.get("src_exclude") and path.name.endswith(lang["src_exclude"]):
                continue
            if any(p in path.parts for p in ("node_modules", "bin", "obj", "target", ".build", "dist")):
                continue
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def test_lines(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [" ".join(l.split()) for l in lines if l.strip() and not l.lstrip().startswith("#")]


def check_algorithm_doc() -> list[str]:
    """The pseudocode must name every error code once, in the order the code checks them."""
    path = ROOT / ALGORITHM_DOC
    if not path.is_file():
        return [f"{ALGORITHM_DOC} is missing"]
    text = path.read_text(encoding="utf-8")
    m = re.search(r"<!-- check-order:start -->(.*?)<!-- check-order:end -->", text, re.S)
    if not m:
        return [f"{ALGORITHM_DOC}: no <!-- check-order:start/end --> block"]
    found = re.findall(r"\breturn\s+([A-Z_]{4,})\b", m.group(1))
    found = [code for code in found if code in ERRORS]
    if found != CHECK_ORDER:
        return [f"{ALGORITHM_DOC}: the pseudocode returns {found}, expected the check order {CHECK_ORDER}"]
    return []


def main() -> int:
    problems: list[str] = []
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    reference_tests: tuple[str, list[str]] | None = None

    for name, lang in LANGUAGES.items():
        text = source_text(lang)
        if not text:
            problems.append(f"{name}: no source files found in {lang['src']}")
            continue
        for code, message in ERRORS.items():
            if code not in text:
                problems.append(f"{name}: error code {code} not found in the sources")
            if message not in text:
                problems.append(f"{name}: message for {code} differs or is missing (expected: {message!r})")
        if CONTROL_KEY not in text:
            problems.append(f"{name}: control key {CONTROL_KEY} not found")

        for f in lang["files"]:
            if not (ROOT / f).is_file():
                problems.append(f"{name}: missing {f}")
        if not re.search(rf"^  {re.escape(lang['ci'])}:\s*$", ci, re.M):
            problems.append(f"{name}: no CI job '{lang['ci']}' in .github/workflows/ci.yml")
        if lang["readme"] not in readme:
            problems.append(f"{name}: README has no section {lang['readme']!r}")

        if lang["my_tests"]:
            path = ROOT / lang["my_tests"]
            if not path.is_file():
                problems.append(f"{name}: missing {lang['my_tests']}")
            else:
                lines = test_lines(path)
                if reference_tests is None:
                    reference_tests = (lang["my_tests"], lines)
                elif lines != reference_tests[1]:
                    problems.append(f"{name}: test lines of {lang['my_tests']} differ from {reference_tests[0]}")

    if set(CHECK_ORDER) != set(ERRORS):
        problems.append("CHECK_ORDER and ERRORS in this script name different codes")
    problems += check_algorithm_doc()

    if problems:
        print("FAIL: the languages are out of step:")
        for p in problems:
            print("  - " + p)
        return 1
    print(f"PASS: {len(LANGUAGES)} languages share the same {len(ERRORS)} error codes and messages, "
          "the control key, the required files, CI jobs, README sections and my_tests.txt cases; "
          f"{ALGORITHM_DOC} shows the checks in the same order.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
