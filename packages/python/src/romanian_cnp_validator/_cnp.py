from __future__ import annotations

from datetime import date
from typing import Optional, Union

from ._counties import COUNTIES
from ._dates import age_at, is_real_date, to_date
from ._types import CnpError, CnpInfo, County, DateInput, Sex, ValidationResult

CONTROL_KEY = "279146358279"
"""The "magic number": weights applied to the first 12 digits."""

_COUNTY_BY_CODE = {c.code: c for c in COUNTIES}
_CENTURY_BY_S = {"1": 1900, "2": 1900, "3": 1800, "4": 1800, "5": 2000, "6": 2000}
_DIGITS = frozenset("0123456789")


def get_county(code: str) -> Optional[County]:
    """Looks up a JJ code ("01" to "52", "70"). Returns None for unknown codes."""
    return _COUNTY_BY_CODE.get(code)


def compute_control_digit(first12: str) -> int:
    """Computes the control digit (C) for the first 12 digits of a CNP.

    Multiply each digit by its weight in 279146358279, add everything up and
    take the remainder of the division by 11; a remainder of 10 becomes 1.
    """
    if not isinstance(first12, str) or len(first12) != 12 or not set(first12) <= _DIGITS:
        raise TypeError("compute_control_digit expects exactly 12 digits as a string")
    remainder = sum(int(d) * int(w) for d, w in zip(first12, CONTROL_KEY)) % 11
    return 1 if remainder == 10 else remainder


def _infer_resident_year(yy: int, month: int, day: int, ref: date) -> int:
    """Resolves the full year for foreign residents (S = 7/8), whose CNP carries
    no century: the most recent year ending in ``yy`` that does not put the
    birth date after ``ref``."""
    base = ref.year - ref.year % 100
    for year in (base + yy, base - 100 + yy):
        if is_real_date(year, month, day) and date(year, month, day) <= ref:
            return year
    # Not a real date in either century (e.g. 31 February): the date check reports it.
    return base - 100 + yy


def _analyze(cnp: object, reference_date: Optional[DateInput]) -> Union[CnpError, CnpInfo]:
    if not isinstance(cnp, str):
        return CnpError.NOT_A_STRING
    if len(cnp) != 13:
        return CnpError.INVALID_LENGTH
    if not set(cnp) <= _DIGITS:
        return CnpError.NON_DIGIT

    ref = to_date(reference_date, "reference_date")
    s = cnp[0]
    if s == "9":
        return CnpError.NIF_NOT_CNP
    if s == "0":
        return CnpError.INVALID_SEX_DIGIT

    resident = s in ("7", "8")
    sex: Sex = "male" if int(s) % 2 == 1 else "female"
    yy, month, day = int(cnp[1:3]), int(cnp[3:5]), int(cnp[5:7])
    year = _infer_resident_year(yy, month, day, ref) if resident else _CENTURY_BY_S[s] + yy

    if not is_real_date(year, month, day):
        return CnpError.INVALID_DATE
    birth = date(year, month, day)
    if birth > ref:
        return CnpError.FUTURE_DATE

    county = get_county(cnp[7:9])
    if county is None:
        return CnpError.INVALID_COUNTY
    if county.valid_until is not None and birth > county.valid_until:
        return CnpError.COUNTY_NOT_VALID_FOR_DATE

    sequence = int(cnp[9:12])
    if sequence == 0:
        return CnpError.INVALID_SEQUENCE

    control_digit = int(cnp[12])
    if compute_control_digit(cnp[:12]) != control_digit:
        return CnpError.INVALID_CONTROL_DIGIT

    return CnpInfo(
        cnp=cnp,
        sex=sex,
        birth_date=birth,
        age=age_at(birth, ref),
        century_inferred=resident,
        resident=resident,
        county=county,
        sequence=sequence,
        control_digit=control_digit,
    )


def validate(cnp: object, *, reference_date: Optional[DateInput] = None) -> ValidationResult:
    """Full validation with a machine-readable reason on failure.

    ``reference_date`` is the "today" used to reject future birth dates, compute
    ages and infer the century of foreign residents. Defaults to today.
    """
    result = _analyze(cnp, reference_date)
    if isinstance(result, CnpError):
        return ValidationResult(valid=False, error=result, message=result.message)
    return ValidationResult(valid=True)


def is_valid(cnp: object, *, reference_date: Optional[DateInput] = None) -> bool:
    """True when ``cnp`` is a valid Romanian CNP."""
    return isinstance(_analyze(cnp, reference_date), CnpInfo)


def parse(cnp: object, *, reference_date: Optional[DateInput] = None) -> Optional[CnpInfo]:
    """Extracts everything a valid CNP encodes. Returns None when the CNP is
    invalid (use :func:`validate` to learn why)."""
    result = _analyze(cnp, reference_date)
    return result if isinstance(result, CnpInfo) else None
