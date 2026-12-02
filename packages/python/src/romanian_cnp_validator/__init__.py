"""Validate, parse and generate Romanian personal numeric codes (CNP).

>>> from romanian_cnp_validator import is_valid, parse
>>> is_valid("1900101120013", reference_date="2026-12-01")
True
>>> parse("1900101120013", reference_date="2026-12-01").county.name
'Cluj'
"""

from ._cnp import CONTROL_KEY, compute_control_digit, get_county, is_valid, parse, validate
from ._counties import COUNTIES
from ._generate import generate
from ._types import CnpError, CnpInfo, County, CountyType, DateInput, Sex, ValidationResult

__version__ = "1.0.0"

__all__ = [
    "CONTROL_KEY",
    "COUNTIES",
    "CnpError",
    "CnpInfo",
    "County",
    "CountyType",
    "DateInput",
    "Sex",
    "ValidationResult",
    "compute_control_digit",
    "generate",
    "get_county",
    "is_valid",
    "parse",
    "validate",
]
