#!/usr/bin/env python3
"""Sets the version of every package and every version shown in the READMEs.

    python .claude/skills/release/scripts/bump_version.py 1.0.0          # apply
    python .claude/skills/release/scripts/bump_version.py 1.0.0 --check  # only show what would change

Each entry below must match exactly the expected number of times; otherwise
nothing is written, so a manifest that changed shape is noticed instead of
silently skipped. Packagist (composer.json), Go modules and SwiftPM take their
version from git tags only, so they have no entry here (see the release skill).
Standard library only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
V = r"\d+\.\d+\.\d+"

# (file, pattern with one group = the version to replace, expected matches, replacement builder)
# The builders receive (full, major, minor_series) and return the new version text.
RULES = [
    ("packages/javascript/package.json", rf'"version": "({V})"', 1, "full"),
    ("packages/javascript/package-lock.json", rf'"name": "romanian-cnp-validator",\s*"version": "({V})"', 2, "full"),
    ("packages/python/pyproject.toml", rf'^version = "({V})"', 1, "full"),
    ("packages/python/src/romanian_cnp_validator/__init__.py", rf'__version__ = "({V})"', 1, "full"),
    ("packages/c/CMakeLists.txt", rf"VERSION ({V})\n", 1, "full"),
    ("packages/csharp/src/RomanianCnpValidator/RomanianCnpValidator.csproj", rf"<Version>({V})</Version>", 1, "full"),
    ("packages/java/pom.xml", rf"<artifactId>romanian-cnp-validator</artifactId>\s*<version>({V})</version>", 1, "full"),
    ("packages/rust/Cargo.toml", rf'^version = "({V})"', 1, "full"),
    ("examples/rust/Cargo.toml", rf'^version = "({V})"', 1, "full"),
    ("scripts/cross-check/rust/Cargo.toml", rf'^version = "({V})"', 1, "full"),
    # Cargo.lock files are committed; the packages in them are all ours (no dependencies)
    ("packages/rust/Cargo.lock", rf'^name = "[\w-]+"\nversion = "({V})"', 1, "full"),
    ("examples/rust/Cargo.lock", rf'^name = "[\w-]+"\nversion = "({V})"', 2, "full"),
    ("scripts/cross-check/rust/Cargo.lock", rf'^name = "[\w-]+"\nversion = "({V})"', 2, "full"),
    # READMEs: pinned versions shown to readers
    ("README.md", rf"romanian-cnp-validator@v({V})/packages/javascript", 1, "full"),      # jsDelivr from GitHub (tag)
    ("README.md", rf"pin an exact version \(`@({V})`\)", 1, "full"),
    ("README.md", rf"Use a release tag \(`@v({V})`\)", 1, "full"),
    ("README.md", rf"GIT_TAG v({V})", 1, "full"),
    ("README.md", rf"<version>({V})</version>", 1, "full"),
    ("README.md", rf"romanian-cnp-validator:({V})\"\)", 1, "full"),
    ("README.md", rf'from: "({V})"\)', 1, "full"),
    ("README.md", rf"cdn\.jsdelivr\.net/npm/romanian-cnp-validator@(\d+)/", 1, "major"),
    ("README.md", rf"unpkg\.com/romanian-cnp-validator@(\d+)/", 1, "major"),
    ("packages/javascript/README.md", rf"romanian-cnp-validator@(\d+)/", 1, "major"),
    ("packages/c/README.md", rf"GIT_TAG v({V})", 1, "full"),
    ("packages/java/README.md", rf"<version>({V})</version>", 1, "full"),
    ("packages/java/README.md", rf"romanian-cnp-validator:({V})\"\)", 1, "full"),
    ("packages/rust/README.md", rf'romanian-cnp-validator = "(\d+\.\d+)"', 1, "series"),
    ("packages/swift/README.md", rf'from: "({V})"\)', 1, "full"),
    ("site/index.html", rf"romanian-cnp-validator@(\d+)/dist", 1, "major"),
]


def main() -> int:
    if len(sys.argv) < 2 or not re.fullmatch(V, sys.argv[1]):
        print(__doc__)
        return 2
    full = sys.argv[1]
    major, minor = full.split(".")[:2]
    # Cargo treats 0.x as its own series ("0.1"); from 1.0 the major is enough, but "1.0" is clearer to readers.
    new = {"full": full, "major": major, "series": f"{major}.{minor}"}
    check_only = "--check" in sys.argv

    contents: dict[str, str] = {}
    problems: list[str] = []
    changes: list[str] = []
    for rel, pattern, expected, kind in RULES:
        path = ROOT / rel
        text = contents.get(rel) or path.read_text(encoding="utf-8")
        regex = re.compile(pattern, re.M)
        matches = list(regex.finditer(text))
        if len(matches) != expected:
            problems.append(f"{rel}: pattern {pattern!r} matched {len(matches)} times, expected {expected}")
            continue
        for m in reversed(matches):
            old = m.group(1)
            if old != new[kind]:
                changes.append(f"{rel}: {old} -> {new[kind]}")
            text = text[: m.start(1)] + new[kind] + text[m.end(1):]
        contents[rel] = text

    if problems:
        print("Nothing written; fix these patterns first:")
        for p in problems:
            print("  - " + p)
        return 1
    for line in changes:
        print(line)
    if not changes:
        print(f"Already at {full}.")
    if check_only:
        return 0
    for rel, text in contents.items():
        (ROOT / rel).write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {len(contents)} files. Next: run verify-all, then commit and tag (see the release skill).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
