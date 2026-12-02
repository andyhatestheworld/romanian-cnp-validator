"""Runs the shared test vectors from spec/test-vectors.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from romanian_cnp_validator import CnpError, is_valid, parse, validate

VECTORS: dict[str, Any] = json.loads(
    (Path(__file__).resolve().parents[3] / "spec" / "test-vectors.json").read_text(encoding="utf-8")
)
REF: str = VECTORS["referenceDate"]


@pytest.mark.parametrize("case", VECTORS["valid"], ids=lambda c: f"{c['cnp']} {c['description']}")
def test_valid(case: dict[str, Any]) -> None:
    cnp = case["cnp"]
    assert validate(cnp, reference_date=REF).valid
    assert is_valid(cnp, reference_date=REF)
    info = parse(cnp, reference_date=REF)
    assert info is not None
    assert {
        "sex": info.sex,
        "birthDate": info.birth_date.isoformat(),
        "centuryInferred": info.century_inferred,
        "resident": info.resident,
        "countyCode": info.county.code,
        "sequence": info.sequence,
    } == case["expected"]


@pytest.mark.parametrize("case", VECTORS["invalid"], ids=lambda c: f"{c['cnp']!r} {c['description']}")
def test_invalid(case: dict[str, Any]) -> None:
    cnp = case["cnp"]
    result = validate(cnp, reference_date=REF)
    assert not result.valid
    assert result.error == CnpError(case["error"])
    assert result.error == case["error"]
    assert not is_valid(cnp, reference_date=REF)
    assert parse(cnp, reference_date=REF) is None
