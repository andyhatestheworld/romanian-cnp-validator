#!/usr/bin/env python3
"""Terminal playground for the Python package.

Uses the local source in packages/python/src, so nothing needs to be installed
(Python 3.11+, standard library only). Run it without arguments for a menu:

    python examples/python/playground.py

or call a command directly:

    python examples/python/playground.py validate 1900101120013
    python examples/python/playground.py generate --sex female --min-age 18 --max-age 30 --count 5
    python examples/python/playground.py test vectors
    python examples/python/playground.py test mine            # runs my_tests.txt
    python examples/python/playground.py test stress --count 20000

The test commands exit with code 1 when a test fails.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable, Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "packages" / "python" / "src"))

from romanian_cnp_validator import COUNTIES, CnpInfo, generate, parse, validate  # noqa: E402

VECTORS_FILE = ROOT / "spec" / "test-vectors.json"
MY_TESTS_FILE = HERE / "my_tests.txt"


@dataclass
class Outcome:
    name: str
    input: str
    passed: bool
    details: str = ""


@dataclass
class Report:
    outcomes: list[Outcome] = field(default_factory=list)

    def failed(self) -> list[Outcome]:
        return [o for o in self.outcomes if not o.passed]


# ---- helpers ------------------------------------------------------------------


def print_info(info: CnpInfo) -> None:
    c = info.county
    rows = [
        ("sex", info.sex),
        ("birth date", info.birth_date.isoformat()),
        ("age", str(info.age)),
        ("century inferred", str(info.century_inferred)),
        ("resident", str(info.resident)),
        ("county", f"{c.code} - {c.name} ({c.iso3166_2 or 'no ISO code'}, {c.type})"),
        ("sequence", f"{info.sequence:03d}"),
        ("control digit", str(info.control_digit)),
    ]
    for label, value in rows:
        print(f"  {label:<17} {value}")


def check_cnp(cnp: str, reference_date: Optional[str]) -> None:
    result = validate(cnp, reference_date=reference_date)
    if result.valid:
        print(f"{cnp}: VALID")
        info = parse(cnp, reference_date=reference_date)
        assert info is not None
        print_info(info)
    else:
        print(f"{cnp}: INVALID ({result.error}) {result.message}")


def compare_fields(info: CnpInfo, expected: dict[str, str]) -> list[str]:
    actual = {
        "sex": info.sex,
        "birthDate": info.birth_date.isoformat(),
        "age": str(info.age),
        "county": info.county.code,
        "countyCode": info.county.code,
        "resident": str(info.resident).lower(),
        "centuryInferred": str(info.century_inferred).lower(),
        "sequence": str(info.sequence),
    }
    aliases = {"birth_date": "birthDate", "century_inferred": "centuryInferred", "county_code": "countyCode"}
    problems = []
    for key, value in expected.items():
        key = aliases.get(key, key)
        got = actual.get(key)
        if got is None:
            problems.append(f"{key}: unknown field")
        elif got != str(value).lower() and got != str(value):
            problems.append(f"{key}: expected {value}, got {got}")
    return problems


def run_case(cnp: str, expected: str, fields: dict[str, str], reference_date: str) -> tuple[bool, str]:
    try:
        result = validate(cnp, reference_date=reference_date)
    except (TypeError, ValueError) as e:
        return False, f"{type(e).__name__}: {e}"
    if expected == "valid":
        if not result.valid:
            return False, f"expected valid, got {result.error}"
        info = parse(cnp, reference_date=reference_date)
        assert info is not None
        problems = compare_fields(info, fields)
        return not problems, "; ".join(problems)
    if result.valid:
        return False, f"expected {expected}, but the CNP is valid"
    if result.error != expected:
        return False, f"expected {expected}, got {result.error}"
    return True, ""


def print_report(report: Report, verbose: bool) -> int:
    shown = [o for o in report.outcomes if verbose or not o.passed]
    for o in shown:
        line = f"{'PASS' if o.passed else 'FAIL'}  {o.input:<15} {o.name}"
        print(line + (f"\n      {o.details}" if o.details else ""))
    if shown:
        print()
    failed = report.failed()
    total = len(report.outcomes)
    if failed:
        print(f"FAIL: {len(failed)} of {total} tests failed.")
        return 1
    print(f"PASS: all {total} tests passed.")
    return 0


# ---- tests --------------------------------------------------------------------


def test_vectors(verbose: bool) -> int:
    v = json.loads(VECTORS_FILE.read_text(encoding="utf-8"))
    ref = v["referenceDate"]
    report = Report()
    for case in v["valid"]:
        ok, details = run_case(case["cnp"], "valid", case["expected"], ref)
        report.outcomes.append(Outcome(case["description"], case["cnp"], ok, details))
    for case in v["invalid"]:
        ok, details = run_case(case["cnp"], case["error"], {}, ref)
        report.outcomes.append(Outcome(f"{case['description']} ({case['error']})", repr(case["cnp"]), ok, details))
    print(f"Shared test vectors (reference date {ref})\n")
    return print_report(report, verbose)


def test_mine(path: Path, reference_date: Optional[str], verbose: bool) -> int:
    if not path.exists():
        print(f"{path} not found.")
        return 1
    ref = reference_date or date.today().isoformat()
    report = Report()
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cnp, *rest = line.split()
        expected = rest[0] if rest else "valid"
        fields: dict[str, str] = {}
        unreadable = []
        for token in rest[1:]:
            key, sep, value = token.partition("=")
            if sep and key:
                fields[key] = value
            else:
                unreadable.append(token)
        name = f"line {number}: {' '.join(rest) or 'valid'}"
        if unreadable:
            report.outcomes.append(Outcome(name, cnp, False, f'cannot read "{" ".join(unreadable)}", use key=value'))
            continue
        ok, details = run_case(cnp, expected, fields, ref)
        report.outcomes.append(Outcome(name, cnp, ok, details))
    if not report.outcomes:
        print("No tests to run.")
        return 0
    print(f"Your tests from {path.name} (reference date {ref})\n")
    return print_report(report, verbose)


def test_stress(count: int, seed: Optional[int]) -> int:
    rng = random.Random(seed)
    ref = date.today()
    codes = [c.code for c in COUNTIES if c.code not in ("47", "48")]
    report = Report()  # only failures are recorded
    started = time.perf_counter()
    for _ in range(count):
        sex = rng.choice(["male", "female"])
        resident = rng.random() < 0.25
        county = rng.choice(codes)
        options = f"sex={sex} resident={resident} county={county} age=18-80"
        try:
            cnp = generate(
                sex=sex,  # type: ignore[arg-type]
                resident=resident,
                county=county,
                min_age=18,
                max_age=80,
                reference_date=ref,
                rng=rng,
            )
        except ValueError as e:
            report.outcomes.append(Outcome(options, "(none)", False, str(e)))
            continue
        info = parse(cnp, reference_date=ref)
        if info is None:
            problems = [str(validate(cnp, reference_date=ref).error)]
        else:
            problems = compare_fields(info, {"sex": sex, "resident": str(resident), "county": county})
            if not 18 <= info.age <= 80:
                problems.append(f"age {info.age} outside 18-80")
        if problems:
            report.outcomes.append(Outcome(options, cnp, False, "; ".join(problems)))
            if len(report.outcomes) >= 20:
                break
    elapsed = int((time.perf_counter() - started) * 1000)
    if not report.outcomes:
        print(f"PASS: {count} generated CNPs, all valid and matching their options ({elapsed} ms).")
        return 0
    for o in report.outcomes:
        print(f"FAIL  {o.input:<15} {o.name}\n      {o.details}")
    print(f"\nFAIL: stopped after {len(report.outcomes)} failing CNPs.")
    return 1


# ---- generate -------------------------------------------------------------------


def do_generate(args: argparse.Namespace) -> int:
    rng = random.Random(args.seed) if args.seed is not None else None
    try:
        for _ in range(args.count):
            print(
                generate(
                    sex=args.sex,
                    birth_date=args.birth_date,
                    min_age=args.min_age,
                    max_age=args.max_age,
                    county=args.county,
                    resident=args.resident,
                    reference_date=args.date,
                    rng=rng,
                )
            )
    except ValueError as e:
        print(f"Error: {e}")
        return 1
    return 0


# ---- interactive menu -------------------------------------------------------------


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    answer = input(f"{prompt}{suffix}: ").strip()
    return answer or default


def menu() -> int:
    actions: dict[str, tuple[str, Callable[[], object]]] = {
        "1": ("Validate & parse a CNP", lambda: check_cnp(ask("CNP"), None)),
        "2": ("Generate CNPs", menu_generate),
        "3": ("Run the shared test vectors", lambda: test_vectors(verbose=True)),
        "4": (f"Run your own tests ({MY_TESTS_FILE.name})", lambda: test_mine(MY_TESTS_FILE, None, verbose=True)),
        "5": ("Run the generator stress test", lambda: test_stress(int(ask("How many", "10000")), None)),
    }
    print("Romanian CNP Validator: Python playground")
    while True:
        print()
        for key, (label, _) in actions.items():
            print(f"  {key}. {label}")
        print("  q. Quit")
        choice = ask("\nChoose").lower()
        if choice in ("q", "quit", "exit"):
            return 0
        if choice not in actions:
            print("Unknown choice.")
            continue
        print()
        try:
            actions[choice][1]()
        except (ValueError, TypeError) as e:
            print(f"Error: {e}")


def menu_generate() -> None:
    sex = ask("Sex (male/female, empty = any)") or None
    min_age = int(ask("Minimum age", "0"))
    max_age = int(ask("Maximum age", "100"))
    county = ask("County code (empty = any)") or None
    resident = ask("Foreign resident? (y/n)", "n").lower().startswith("y")
    count = int(ask("How many", "5"))
    for _ in range(count):
        print(generate(sex=sex, min_age=min_age, max_age=max_age, county=county, resident=resident))  # type: ignore[arg-type]


# ---- entry point --------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Python playground for romanian-cnp-validator.")
    sub = p.add_subparsers(dest="command")

    v = sub.add_parser("validate", help="validate and parse one or more CNPs")
    v.add_argument("cnp", nargs="+")
    v.add_argument("--date", help="reference date, YYYY-MM-DD (default: today)")

    g = sub.add_parser("generate", help="generate valid CNPs")
    g.add_argument("--sex", choices=["male", "female"])
    g.add_argument("--birth-date", help="exact birth date, YYYY-MM-DD")
    g.add_argument("--min-age", type=int, default=0)
    g.add_argument("--max-age", type=int, default=100)
    g.add_argument("--county", help="two-digit county code, e.g. 12")
    g.add_argument("--resident", action="store_true", help="foreign resident (S = 7/8)")
    g.add_argument("--count", type=int, default=1)
    g.add_argument("--seed", type=int, help="seed for reproducible output")
    g.add_argument("--date", help="reference date, YYYY-MM-DD (default: today)")

    t = sub.add_parser("test", help="run automatic tests")
    t.add_argument("suite", choices=["vectors", "mine", "stress"])
    t.add_argument("file", nargs="?", type=Path, default=MY_TESTS_FILE, help="tests file for 'mine'")
    t.add_argument("--date", help="reference date for 'mine', YYYY-MM-DD (default: today)")
    t.add_argument("--count", type=int, default=10000, help="CNPs to generate for 'stress'")
    t.add_argument("--seed", type=int, help="seed for 'stress'")
    t.add_argument("-v", "--verbose", action="store_true", help="also list passing tests")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # county names have diacritics
    args = build_parser().parse_args(argv)
    try:
        if args.command is None:
            return menu()
        if args.command == "validate":
            for cnp in args.cnp:
                check_cnp(cnp, args.date)
            return 0
        if args.command == "generate":
            return do_generate(args)
        if args.suite == "vectors":
            return test_vectors(args.verbose)
        if args.suite == "mine":
            return test_mine(args.file, args.date, args.verbose)
        return test_stress(args.count, args.seed)
    except (KeyboardInterrupt, EOFError):
        print()
        return 130
    except ValueError as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
