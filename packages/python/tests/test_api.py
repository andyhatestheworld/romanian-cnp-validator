# Mirrors packages/javascript/test/api.test.ts one-to-one: keep the two files in sync.
from __future__ import annotations

import dataclasses
import random
from datetime import date, datetime

import pytest

from romanian_cnp_validator import (
    CONTROL_KEY,
    COUNTIES,
    CnpError,
    Sex,
    compute_control_digit,
    generate,
    get_county,
    is_valid,
    parse,
    validate,
)

REF = "2026-12-01"


# ---- compute_control_digit -------------------------------------------------


def test_control_digit_applies_the_weights() -> None:
    # 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
    assert CONTROL_KEY == "279146358279"
    assert compute_control_digit("190010112001") == 3


def test_control_digit_remainder_10_becomes_1() -> None:
    assert compute_control_digit("190010112003") == 1


@pytest.mark.parametrize("bad", ["19001011200", "1900101120011", "19001011200A", 190010112001])
def test_control_digit_rejects_anything_but_12_digits(bad: object) -> None:
    with pytest.raises(TypeError):
        compute_control_digit(bad)  # type: ignore[arg-type]


# ---- validate / is_valid ---------------------------------------------------


@pytest.mark.parametrize("bad", [1900101120013, None, b"1900101120013"])
def test_rejects_non_strings(bad: object) -> None:
    assert validate(bad).error == CnpError.NOT_A_STRING


def test_result_is_truthy_and_has_a_message() -> None:
    assert validate("1900101120013", reference_date=REF)
    result = validate("1900101120014", reference_date=REF)
    assert not result
    assert result.message is not None and "control digit" in result.message
    assert str(result.error) == "INVALID_CONTROL_DIGIT"


def test_reference_date_accepts_date_datetime_and_string() -> None:
    for ref in (date(2026, 12, 1), datetime(2026, 12, 1, 23, 59), REF):
        assert is_valid("5000229400502", reference_date=ref)


@pytest.mark.parametrize("bad", ["2026-02-30", "2026-1-1", "20261201", "not a date"])
def test_rejects_malformed_reference_date(bad: str) -> None:
    with pytest.raises(ValueError):
        validate("5000229400502", reference_date=bad)


def test_default_reference_date_is_today() -> None:
    assert is_valid(generate())


# ---- parse ------------------------------------------------------------------


def test_parse_returns_every_component() -> None:
    info = parse("2851231431232", reference_date=REF)
    assert info is not None
    assert info.cnp == "2851231431232"
    assert info.sex == "female"
    assert info.birth_date == date(1985, 12, 31)
    assert info.age == 40
    assert info.century_inferred is False
    assert info.resident is False
    assert info.county == get_county("43")
    assert info.county.name == "București, Sectorul 3"
    assert info.sequence == 123
    assert info.control_digit == 2


def test_age_around_the_birthday() -> None:
    assert parse("1900101120013", reference_date="2026-12-31").age == 36  # type: ignore[union-attr]
    assert parse("1900101120013", reference_date="2027-01-01").age == 37  # type: ignore[union-attr]


def test_national_code_70() -> None:
    info = parse("6240615700018", reference_date=REF)
    assert info is not None
    assert (info.county.code, info.county.type, info.county.iso3166_2) == ("70", "national", None)


def test_parse_result_is_immutable() -> None:
    info = parse("1900101120013", reference_date=REF)
    with pytest.raises(AttributeError):
        info.sex = "female"  # type: ignore[misc, union-attr]


# ---- counties ----------------------------------------------------------------


def test_county_table() -> None:
    assert len(COUNTIES) == 51
    assert sum(c.type == "county" for c in COUNTIES) == 41
    assert get_county("47").valid_until == date(1979, 8, 3)  # type: ignore[union-attr]
    assert get_county("99") is None


def test_county_table_cannot_be_modified() -> None:
    assert isinstance(COUNTIES, tuple)
    with pytest.raises(dataclasses.FrozenInstanceError):
        COUNTIES[0].name = "x"  # type: ignore[misc]


# ---- generate ------------------------------------------------------------------


def test_generate_property() -> None:
    rng = random.Random(42)
    for i in range(5000):
        resident = i % 4 == 0
        sex: Sex = "male" if i % 2 == 0 else "female"
        cnp = generate(sex=sex, resident=resident, max_age=99 if resident else 120, reference_date=REF, rng=rng)
        info = parse(cnp, reference_date=REF)
        assert info is not None, cnp
        assert info.sex == sex
        assert info.resident == resident
        assert info.county.code != "70"


def test_generate_is_reproducible_with_a_seed() -> None:
    a = [generate(reference_date=REF, rng=random.Random(7)) for _ in range(3)]
    b = [generate(reference_date=REF, rng=random.Random(7)) for _ in range(3)]
    assert a == b


def test_generate_exact_options() -> None:
    cnp = generate(sex="female", birth_date="2000-02-29", county="12", sequence=7, reference_date=REF)
    assert cnp[:12] == "600022912007"
    assert parse(cnp, reference_date=REF).birth_date == date(2000, 2, 29)  # type: ignore[union-attr]


def test_generate_age_range() -> None:
    rng = random.Random(7)
    for _ in range(1000):
        info = parse(generate(min_age=18, max_age=25, reference_date=REF, rng=rng), reference_date=REF)
        assert info is not None and 18 <= info.age <= 25


@pytest.mark.parametrize(
    ("kwargs", "first_digit"),
    [
        ({"sex": "male", "birth_date": "1850-06-01"}, "3"),
        ({"sex": "female", "birth_date": "1950-06-01"}, "2"),
        ({"sex": "male", "birth_date": "2010-06-01"}, "5"),
        ({"sex": "female", "birth_date": date(2010, 6, 1), "resident": True}, "8"),
    ],
)
def test_generate_century_digit(kwargs: dict[str, object], first_digit: str) -> None:
    assert generate(reference_date=REF, **kwargs)[0] == first_digit  # type: ignore[arg-type]


def test_generate_defunct_sectors() -> None:
    with pytest.raises(ValueError, match="1979-08-03"):
        generate(birth_date="1979-08-04", county="47", reference_date=REF)
    assert is_valid(generate(birth_date="1979-08-03", county="48", reference_date=REF), reference_date=REF)
    # Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
    rng = random.Random(3)
    for _ in range(200):
        assert is_valid(generate(county="47", reference_date=REF, rng=rng), reference_date=REF)
    with pytest.raises(ValueError, match="Could not generate"):
        generate(county="47", max_age=30, reference_date=REF)


def test_generate_refuses_resident_dates_that_cannot_round_trip() -> None:
    with pytest.raises(ValueError, match="2020-01-01"):
        generate(resident=True, birth_date="1920-01-01", reference_date=REF)
    # Regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
    with pytest.raises(ValueError, match="2020-01-01"):
        generate(resident=True, birth_date="1920-01-01", county="47", reference_date=REF)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"county": "99"},
        {"sequence": 0},
        {"sequence": 1000},
        {"min_age": 30, "max_age": 20},
        {"birth_date": "2030-01-01", "reference_date": REF},
        {"birth_date": "1799-12-31", "reference_date": "1850-01-01"},
        {"sex": "other"},
    ],
)
def test_generate_rejects_bad_options(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        generate(**kwargs)  # type: ignore[arg-type]
