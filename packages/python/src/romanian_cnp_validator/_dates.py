from __future__ import annotations

import calendar
import re
from datetime import date, datetime
from typing import Optional

from ._types import DateInput

_ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def to_date(value: Optional[DateInput], label: str = "date") -> date:
    """Normalises a date-like input. ``None`` means today."""
    if value is None:
        return date.today()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        m = _ISO_DATE.fullmatch(value)
        if m:
            try:
                return date(int(m[1]), int(m[2]), int(m[3]))
            except ValueError:
                pass
        raise ValueError(f'{label} must be a real date in YYYY-MM-DD format, got "{value}"')
    raise TypeError(f"{label} must be a date or a YYYY-MM-DD string")


def is_real_date(year: int, month: int, day: int) -> bool:
    return 1 <= month <= 12 and 1 <= day <= calendar.monthrange(year, month)[1]


def age_at(birth: date, ref: date) -> int:
    """Full years between ``birth`` and ``ref``."""
    return ref.year - birth.year - ((ref.month, ref.day) < (birth.month, birth.day))


def minus_years(d: date, years: int) -> date:
    """The same calendar day ``years`` earlier; 29 February falls back to 28 February."""
    year = d.year - years
    return date(year, d.month, min(d.day, calendar.monthrange(year, d.month)[1]))
