#!/usr/bin/env python3
"""Reports what in the CI setup is outdated. Changes nothing.

1. GitHub Actions: every `uses: owner/repo@vN` in .github/workflows whose latest
   release has a newer major version. Old majors get deprecated (for example
   actions built for Node.js 20) and eventually stop working.
2. Language versions in the CI matrix (Python, PHP, Node.js, Go, Java): versions
   that are end-of-life, and newer stable versions that are not tested yet.
   Dates come from https://endoflife.date.

    python .claude/skills/maintain-dependencies/scripts/check_versions.py

Needs network access. Uses the GitHub CLI (`gh`) when it is available, otherwise
the public GitHub API (limited to 60 requests per hour). Standard library only.
Exit code 1 when something is outdated, so it can also run in CI.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
WORKFLOWS = ROOT / ".github" / "workflows"
CI = WORKFLOWS / "ci.yml"
# matrix key in ci.yml -> product name on endoflife.date
PRODUCTS = {"python": "python", "php": "php", "node": "nodejs", "go": "go", "java": "eclipse-temurin"}


def fetch_json(url: str) -> object:
    req = urllib.request.Request(url, headers={"User-Agent": "cnp-validator-version-check"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def latest_release(repo: str) -> str | None:
    gh = shutil.which("gh") or next((str(p) for p in ROOT.glob("tools/gh/bin/gh*") if p.is_file()), None)
    try:
        if gh:
            out = subprocess.run([gh, "api", f"repos/{repo}/releases/latest", "--jq", ".tag_name"],
                                 capture_output=True, text=True, timeout=60)
            if out.returncode == 0 and out.stdout.strip():
                return out.stdout.strip()
        data = fetch_json(f"https://api.github.com/repos/{repo}/releases/latest")
        return str(data["tag_name"]) if isinstance(data, dict) else None
    except Exception:  # noqa: BLE001 - a network problem is reported, not fatal
        return None


def major(tag: str) -> int | None:
    m = re.match(r"v?(\d+)", tag)
    return int(m.group(1)) if m else None


def check_actions() -> list[str]:
    used: dict[str, set[str]] = {}
    for wf in sorted(WORKFLOWS.glob("*.yml")):
        for repo, ref in re.findall(r"uses:\s*([\w.-]+/[\w.-]+)@([\w.]+)", wf.read_text(encoding="utf-8")):
            used.setdefault(repo, set()).add(ref)
    problems = []
    for repo, refs in sorted(used.items()):
        tag = latest_release(repo)
        if tag is None:
            print(f"  ?    {repo}: could not read the latest release")
            continue
        newest = major(tag)
        for ref in sorted(refs):
            current = major(ref)
            if current is not None and newest is not None and newest > current:
                problems.append(f"{repo}@{ref}: latest is {tag}")
                print(f"  OLD  {repo}@{ref} -> {tag}")
            else:
                print(f"  ok   {repo}@{ref} (latest {tag})")
    return problems


def matrix_versions(text: str, key: str) -> list[str]:
    m = re.search(rf"^\s+{key}:\s*\[([^\]]*)\]", text, re.M)
    return [v.strip().strip("'\"") for v in m.group(1).split(",")] if m else []


def check_languages() -> list[str]:
    text = CI.read_text(encoding="utf-8")
    today = dt.date.today().isoformat()
    problems = []
    for key, product in PRODUCTS.items():
        versions = [v for v in matrix_versions(text, key) if re.fullmatch(r"\d+(\.\d+)?", v)]
        if not versions:
            continue
        try:
            cycles = fetch_json(f"https://endoflife.date/api/{product}.json")
        except Exception:  # noqa: BLE001
            print(f"  ?    {key}: could not reach endoflife.date")
            continue
        assert isinstance(cycles, list)
        eol = {str(c["cycle"]): c.get("eol") for c in cycles}
        for v in versions:
            end = eol.get(v)
            if isinstance(end, str) and end <= today:
                problems.append(f"{key} {v}: end of life since {end}")
                print(f"  EOL  {key} {v} (end of life {end})")
            elif end is True:
                problems.append(f"{key} {v}: end of life")
                print(f"  EOL  {key} {v}")
            else:
                print(f"  ok   {key} {v}" + (f" (supported until {end})" if isinstance(end, str) else ""))
        released = [str(c["cycle"]) for c in cycles
                    if not (isinstance(c.get("eol"), str) and c["eol"] <= today) and c.get("eol") is not True]
        newest = released[0] if released else None
        if newest and newest not in versions and not any(v == "stable" for v in matrix_versions(text, key)):
            problems.append(f"{key}: newest supported version {newest} is not in the CI matrix")
            print(f"  NEW  {key} {newest} is not tested yet")
    return problems


def main() -> int:
    print("GitHub Actions:")
    problems = check_actions()
    print("Language versions in the CI matrix:")
    problems += check_languages()
    if problems:
        print(f"\n{len(problems)} item(s) to review. Raising a minimum version is a breaking change:"
              " decide it with the maintainer (see the maintain-dependencies skill).")
        return 1
    print("\nEverything is current.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
