from __future__ import annotations

import random as _random
from datetime import date, timedelta
from typing import Optional

from ._cnp import _infer_resident_year, compute_control_digit, get_county, parse
from ._counties import COUNTIES
from ._dates import minus_years, to_date
from ._types import County, DateInput, Sex

_MIN_BIRTH = date(1800, 1, 1)
_MAX_ATTEMPTS = 1000


def _check_int(value: object, low: int, high: int, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{label} must be an integer between {low} and {high}, got {value!r}")
    return value


def _sex_digit(sex: Sex, year: int, resident: bool) -> int:
    offset = 1 if sex == "male" else 2
    if resident:
        return 6 + offset
    if 1800 <= year <= 1899:
        return 2 + offset
    if 1900 <= year <= 1999:
        return offset
    if 2000 <= year <= 2099:
        return 4 + offset
    raise ValueError(f"A CNP can only encode birth years 1800-2099, got {year}")


def _random_birth_date(ref: date, min_age: int, max_age: int, rng: _random.Random) -> date:
    """A random birth date whose age at ``ref`` is within [min_age, max_age]."""
    latest = minus_years(ref, min_age)
    earliest = max(minus_years(ref, max_age + 1) + timedelta(days=1), _MIN_BIRTH)
    if earliest > latest:
        raise ValueError("No birth date in 1800-01-01 or later fits the requested age range")
    return date.fromordinal(rng.randint(earliest.toordinal(), latest.toordinal()))


def generate(
    *,
    sex: Optional[Sex] = None,
    birth_date: Optional[DateInput] = None,
    min_age: int = 0,
    max_age: int = 100,
    county: Optional[str] = None,
    resident: bool = False,
    sequence: Optional[int] = None,
    reference_date: Optional[DateInput] = None,
    rng: Optional[_random.Random] = None,
) -> str:
    """Builds a valid CNP from preferences. Every field you leave out is random.

    - ``birth_date`` overrides ``min_age`` / ``max_age`` (ages in full years at ``reference_date``).
    - ``county`` is a two-digit JJ code; by default a random code valid for the
      birth date is used (never "70").
    - ``resident=True`` produces a foreign-resident CNP (S = 7/8).
    - Pass ``rng=random.Random(seed)`` for reproducible mock data.

    Generated numbers are structurally valid and may belong to a real person:
    use them for tests and mock data only.
    """
    rng = rng if rng is not None else _random.Random()
    ref = to_date(reference_date, "reference_date")
    if sex is None:
        sex = "male" if rng.random() < 0.5 else "female"
    if sex not in ("male", "female"):
        raise ValueError(f'sex must be "male" or "female", got {sex!r}')

    _check_int(min_age, 0, 300, "min_age")
    _check_int(max_age, min_age, 300, "max_age")
    if sequence is not None:
        _check_int(sequence, 1, 999, "sequence")

    fixed_county: Optional[County] = None
    if county is not None:
        fixed_county = get_county(county)
        if fixed_county is None:
            raise ValueError(f'Unknown county code "{county}"')

    fixed_date = to_date(birth_date, "birth_date") if birth_date is not None else None
    if fixed_date is not None and fixed_date > ref:
        raise ValueError("birth_date is after reference_date")

    # Foreign residents (S = 7/8) carry no century, so only birth dates whose year
    # is inferred correctly are usable; for random dates we simply draw again.
    for _ in range(_MAX_ATTEMPTS):
        birth = fixed_date or _random_birth_date(ref, min_age, max_age, rng)
        s = _sex_digit(sex, birth.year, resident)

        if resident:
            inferred_year = _infer_resident_year(birth.year % 100, birth.month, birth.day, ref)
            if inferred_year != birth.year:
                if fixed_date is None:
                    continue
                raise ValueError(
                    "Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates from the "
                    f"last 100 years can be represented: {birth.isoformat()} would read back as "
                    f"{inferred_year:04d}-{birth.month:02d}-{birth.day:02d}."
                )

        if fixed_county is not None:
            jj = fixed_county
        else:
            eligible = [c for c in COUNTIES if c.code != "70" and (c.valid_until is None or birth <= c.valid_until)]
            jj = rng.choice(eligible)
        if jj.valid_until is not None and birth > jj.valid_until:
            if fixed_date is None:
                continue  # random date too recent for this county: draw another one
            raise ValueError(
                f"County code {jj.code} ({jj.name}) is only valid for births up to {jj.valid_until.isoformat()}"
            )

        nnn = sequence if sequence is not None else rng.randint(1, 999)
        first12 = f"{s}{birth.year % 100:02d}{birth.month:02d}{birth.day:02d}{jj.code}{nnn:03d}"
        cnp = first12 + str(compute_control_digit(first12))

        # Safety net: never hand out a number that our own validator rejects.
        info = parse(cnp, reference_date=ref)
        if info is None or info.birth_date != birth:
            raise RuntimeError(f"Internal error: generated an invalid CNP ({cnp}). Please report this.")
        return cnp
    raise ValueError("Could not generate a CNP that fits the requested age range, county and resident status")
