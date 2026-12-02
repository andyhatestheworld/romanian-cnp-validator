#!/usr/bin/env python3
"""Checks README.md and the hygiene of every tracked file in romanian-cnp-validator.

1. Every tracked text file is plain ASCII, except Romanian letters (ă â î ș ț and
   capitals), which are allowed in real data such as county names and the author's
   name. No emojis, no typographic dashes/arrows/ellipsis/box drawing, and no
   control characters (a backslash-b that turned into a backspace was a real bug).
2. Every in-page link [text](#anchor) in README.md points at an existing heading,
   using GitHub's slug rules, including the -1/-2 suffixes of repeated headings.
3. The References: every [n](#ref-n) citation has an <a id="ref-n"> entry, and
   every entry is cited at least once.
4. Every relative link to a file or folder in README.md exists in the repository.
5. Code fences are balanced.
6. No hard-coded language counts ("seven languages", "all eight packages") that
   go stale whenever a language is added.

Run from anywhere: python .claude/skills/update-readme/scripts/check_readme.py
Standard library only. Exit code 1 and a list of problems when something fails.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ALLOWED_NON_ASCII = set("ăâîșțĂÂÎȘȚ")
SKIP_SUFFIXES = {".lock", ".png", ".jpg", ".jar", ".zip", ".exe", ".dll", ".pdf", ".ico"}
NUMBER_WORDS = "two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen"


def tracked_files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return [ROOT / p for p in out.splitlines() if p]


def github_slugs(text: str) -> set[str]:
    slugs: set[str] = set()
    seen: dict[str, int] = {}
    in_code = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
            continue
        m = None if in_code else re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if not m:
            continue
        base = re.sub(r"[^\w\- ]", "", m.group(2).strip().lower()).replace(" ", "-")
        n = seen.get(base, 0)
        slugs.add(base if n == 0 else f"{base}-{n}")
        seen[base] = n + 1
    for anchor in re.findall(r'<a id="([^"]+)"', text):
        slugs.add(anchor)
    return slugs


def main() -> int:
    problems: list[str] = []

    # 1. file hygiene
    for path in tracked_files():
        if path.suffix.lower() in SKIP_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = path.relative_to(ROOT).as_posix()
        for number, line in enumerate(text.splitlines(), start=1):
            bad = sorted({f"U+{ord(c):04X}" for c in line
                          if (ord(c) > 127 and c not in ALLOWED_NON_ASCII) or (ord(c) < 32 and c not in "\t\r")})
            if bad:
                problems.append(f"{rel}:{number}: forbidden characters {', '.join(bad)}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    # 5. fences (checked first: the slug scan relies on them)
    if sum(1 for l in readme.splitlines() if l.startswith("```")) % 2:
        problems.append("README.md: unbalanced ``` code fences")

    # 2. anchors
    slugs = github_slugs(readme)
    for anchor in sorted(set(re.findall(r"\]\(#([^)]+)\)", readme))):
        if anchor not in slugs:
            problems.append(f"README.md: link to #{anchor} has no matching heading or anchor")

    # 3. references
    defined = set(re.findall(r'<a id="(ref-\d+)"', readme))
    cited = set(re.findall(r"\]\(#(ref-\d+)\)", readme))
    for ref in sorted(defined - cited, key=lambda r: int(r[4:])):
        problems.append(f"README.md: reference {ref} is never cited")

    # 4. relative file links
    for target in sorted(set(re.findall(r"\]\(((?!https?:|#|mailto:)[^)\s]+)\)", readme))):
        path = target.split("#")[0]
        if path and not (ROOT / path).exists():
            problems.append(f"README.md: link to {target} points to a file that does not exist")

    # 6. hard-coded counts
    for m in re.finditer(rf"\b(?:all\s+)?({NUMBER_WORDS})\s+(languages|packages|language packages)\b", readme, re.I):
        line = readme.count("\n", 0, m.start()) + 1
        problems.append(f"README.md:{line}: hard-coded count '{m.group(0)}' goes stale; say 'every package' instead")

    if problems:
        print("FAIL:")
        for p in problems:
            print("  - " + p)
        return 1
    print(f"PASS: tracked files are clean, README has {len(slugs)} anchors, "
          f"{len(defined)} references, valid file links and no hard-coded language counts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
