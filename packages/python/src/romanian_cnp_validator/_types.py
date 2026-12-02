from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Literal, Optional, Union

Sex = Literal["male", "female"]
"""Sex encoded in the first digit (S)."""

CountyType = Literal["county", "municipality", "sector", "national"]
"""What a JJ code refers to."""

DateInput = Union[date, str]
"""A ``date`` / ``datetime`` (its calendar date is used) or a ``YYYY-MM-DD`` string."""


@dataclass(frozen=True)
class County:
    """One entry of the JJ (county) table."""

    code: str
    """Two-digit code, exactly as it appears in the CNP (e.g. "01", "41", "70")."""
    name: str
    """Romanian name with correct diacritics."""
    iso3166_2: Optional[str]
    """ISO 3166-2 subdivision code, or None for the national code 70."""
    type: CountyType
    valid_until: Optional[date]
    """Last birth date (inclusive) for which the code can appear, or None if open-ended."""


class CnpError(str, Enum):
    """Machine-readable reason a CNP was rejected. The checks run in this order.

    Members are also plain strings, so ``CnpError.INVALID_DATE == "INVALID_DATE"``.
    """

    NOT_A_STRING = "NOT_A_STRING"
    INVALID_LENGTH = "INVALID_LENGTH"
    NON_DIGIT = "NON_DIGIT"
    INVALID_SEX_DIGIT = "INVALID_SEX_DIGIT"
    NIF_NOT_CNP = "NIF_NOT_CNP"
    INVALID_DATE = "INVALID_DATE"
    FUTURE_DATE = "FUTURE_DATE"
    INVALID_COUNTY = "INVALID_COUNTY"
    COUNTY_NOT_VALID_FOR_DATE = "COUNTY_NOT_VALID_FOR_DATE"
    INVALID_SEQUENCE = "INVALID_SEQUENCE"
    INVALID_CONTROL_DIGIT = "INVALID_CONTROL_DIGIT"

    @property
    def message(self) -> str:
        return _MESSAGES[self]

    def __str__(self) -> str:
        return self.value


_MESSAGES = {
    CnpError.NOT_A_STRING: "A CNP must be passed as a string.",
    CnpError.INVALID_LENGTH: "A CNP has exactly 13 digits.",
    CnpError.NON_DIGIT: "A CNP contains only the digits 0-9 (no spaces or separators).",
    CnpError.INVALID_SEX_DIGIT: "The first digit (S) must be between 1 and 8.",
    CnpError.NIF_NOT_CNP: "A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP.",
    CnpError.INVALID_DATE: "Digits 2-7 (YYMMDD) are not a real calendar date.",
    CnpError.FUTURE_DATE: "The birth date is in the future.",
    CnpError.INVALID_COUNTY: "Digits 8-9 (JJ) are not a known county code.",
    CnpError.COUNTY_NOT_VALID_FOR_DATE: "This county code was no longer in use on the encoded birth date.",
    CnpError.INVALID_SEQUENCE: "Digits 10-12 (NNN) must be between 001 and 999.",
    CnpError.INVALID_CONTROL_DIGIT: "The control digit (last digit) does not match.",
}


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of :func:`validate`. Truthy when the CNP is valid."""

    valid: bool
    error: Optional[CnpError] = None
    message: Optional[str] = None

    def __bool__(self) -> bool:
        return self.valid


@dataclass(frozen=True)
class CnpInfo:
    """Everything a valid CNP encodes."""

    cnp: str
    sex: Sex
    birth_date: date
    age: int
    """Full years at ``reference_date``."""
    century_inferred: bool
    """True for foreign residents (S = 7/8): the CNP does not encode the century,
    so the year is the most recent one that is not in the future."""
    resident: bool
    """True when S is 7 or 8 (foreign citizen residing in Romania)."""
    county: County
    sequence: int
    """NNN, 1 to 999."""
    control_digit: int
    """C, 0 to 9."""
