// Mirrors packages/python/tests/test_api.py, packages/javascript/test/api.test.ts,
// packages/php/tests/ApiTest.php, packages/c/tests/test_cpp.cpp,
// packages/csharp/tests/RomanianCnpValidator.Tests/ApiTest.cs,
// packages/java/src/test/java/io/github/andyhatestheworld/cnp/ApiTest.java and
// packages/go/api_test.go one-to-one: keep the files in sync. One #[test] per case.
#![allow(missing_docs)]

use romanian_cnp_validator::{self as cnp, CnpError, CountyType, Date, Generator, Sex};

const REF: Date = Date { year: 2026, month: 12, day: 1 };

fn d(year: i32, month: u8, day: u8) -> Date {
    Date::new(year, month, day).unwrap()
}

fn gen() -> Generator {
    Generator::new().reference_date(REF)
}

fn generate_err(g: Generator) -> String {
    let mut g = g;
    g.generate().expect_err("expected an error").to_string()
}

// ---- compute_control_digit ---------------------------------------------------------------

#[test]
fn control_digit_applies_the_weights() {
    // 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
    assert_eq!(cnp::CONTROL_KEY, "279146358279");
    assert_eq!(cnp::compute_control_digit("190010112001"), Some(3));
}

#[test]
fn control_digit_remainder_10_becomes_1() {
    assert_eq!(cnp::compute_control_digit("190010112003"), Some(1));
}

#[test]
fn control_digit_rejects_11_digits() {
    assert_eq!(cnp::compute_control_digit("19001011200"), None);
}

#[test]
fn control_digit_rejects_13_digits() {
    assert_eq!(cnp::compute_control_digit("1900101120011"), None);
}

#[test]
fn control_digit_rejects_a_letter() {
    assert_eq!(cnp::compute_control_digit("19001011200A"), None);
}

#[test]
fn control_digit_rejects_a_multi_byte_character() {
    assert_eq!(cnp::compute_control_digit("19001011200\u{103}"), None);
}

// ---- validate / is_valid --------------------------------------------------------------------
// The other languages reject non-strings here. A Rust &str is always a string, so these
// three check the closest thing: the empty string.

#[test]
fn rejects_empty_string_validate() {
    assert_eq!(cnp::validate(""), Err(CnpError::InvalidLength));
}

#[test]
fn rejects_empty_string_is_valid() {
    assert!(!cnp::is_valid(""));
}

#[test]
fn rejects_empty_string_parse() {
    assert!(cnp::parse("").is_err());
}

#[test]
fn result_has_code_and_message() {
    assert_eq!(cnp::validate_at("1900101120013", REF), Ok(()));
    let err = cnp::validate_at("1900101120014", REF).unwrap_err();
    assert_eq!(err, CnpError::InvalidControlDigit);
    assert_eq!(err.code(), "INVALID_CONTROL_DIGIT");
    assert!(err.to_string().contains("control digit"));
}

#[test]
fn reference_date_accepts_date() {
    assert!(cnp::is_valid_at("5000229400502", d(2026, 12, 1)));
}

// The other languages accept a "YYYY-MM-DD" string here and reject malformed ones.
// In Rust that is Date::parse, so these four check exactly that.

#[test]
fn reference_date_parse_rejects_30_february() {
    assert!(Date::parse("2026-02-30").is_err());
    assert!(Date::new(2026, 2, 30).is_none());
}

#[test]
fn reference_date_parse_rejects_short_month() {
    assert!(Date::parse("2026-1-1").is_err());
}

#[test]
fn reference_date_parse_rejects_no_dashes() {
    assert!(Date::parse("20261201").is_err());
}

#[test]
fn reference_date_parse_rejects_text() {
    assert!(Date::parse("not a date").is_err());
    assert_eq!(Date::parse("2026-12-01"), Ok(REF));
}

#[test]
fn default_reference_date_is_today() {
    assert!(cnp::is_valid(&Generator::new().generate().unwrap()));
}

// ---- parse ---------------------------------------------------------------------------------

#[test]
fn parse_returns_every_component() {
    let info = cnp::parse_at("2851231431232", REF).unwrap();
    assert_eq!(info.cnp, "2851231431232");
    assert_eq!(info.sex, Sex::Female);
    assert_eq!(info.birth_date, d(1985, 12, 31));
    assert_eq!(info.age, 40);
    assert!(!info.century_inferred);
    assert!(!info.resident);
    assert_eq!(info.county, cnp::get_county("43").unwrap());
    assert_eq!(info.county.name, "Bucure\u{219}ti, Sectorul 3");
    assert_eq!(info.sequence, 123);
    assert_eq!(info.control_digit, 2);
}

#[test]
fn age_around_the_birthday() {
    assert_eq!(cnp::parse_at("1900101120013", d(2026, 12, 31)).unwrap().age, 36);
    assert_eq!(cnp::parse_at("1900101120013", d(2027, 1, 1)).unwrap().age, 37);
}

#[test]
fn national_code_70() {
    let county = cnp::parse_at("6240615700018", REF).unwrap().county;
    assert_eq!((county.code, county.county_type, county.iso3166_2), ("70", CountyType::National, None));
}

#[test]
fn parse_result_is_a_value() {
    let mut info = cnp::parse_at("1900101120013", REF).unwrap();
    info.sex = Sex::Female; // changing our copy...
    assert_eq!(cnp::parse_at("1900101120013", REF).unwrap().sex, Sex::Male); // ...does not change the next result
}

// ---- counties -----------------------------------------------------------------------------

#[test]
fn county_table() {
    assert_eq!(cnp::counties().len(), 51);
    assert_eq!(cnp::counties().iter().filter(|c| c.county_type == CountyType::County).count(), 41);
    assert_eq!(cnp::get_county("47").unwrap().valid_until, Some(d(1979, 8, 3)));
    assert!(cnp::get_county("99").is_none());
}

#[test]
fn county_table_cannot_be_modified() {
    // counties() hands out a shared slice: the compiler refuses any write to it,
    // and a copy of an entry does not change the table.
    let mut first = cnp::counties()[0];
    first.name = "x";
    assert_eq!(first.name, "x");
    assert_eq!(cnp::counties()[0].name, "Alba");
}

// ---- generate ---------------------------------------------------------------------------------

#[test]
fn generate_property() {
    let mut g = gen().seed(42);
    for i in 0..5000 {
        let resident = i % 4 == 0;
        let sex = if i % 2 == 0 { Sex::Male } else { Sex::Female };
        let mut one = g.clone().sex(sex).age_range(0, if resident { 99 } else { 120 });
        if resident {
            one = one.resident();
        }
        let c = one.generate().unwrap();
        g = g.seed(i as u64 + 43); // move the shared stream on
        let info = cnp::parse_at(&c, REF).unwrap();
        assert_eq!((info.sex, info.resident), (sex, resident), "{c}");
        assert_ne!(info.county.code, "70");
    }
}

#[test]
fn generate_is_reproducible_with_a_seed() {
    let run = || {
        let mut g = gen().seed(7);
        [g.generate().unwrap(), g.generate().unwrap(), g.generate().unwrap()]
    };
    assert_eq!(run(), run());
}

#[test]
fn generate_exact_options() {
    let c = gen().sex(Sex::Female).birth_date(d(2000, 2, 29)).county("12").sequence(7).generate().unwrap();
    assert_eq!(&c[..12], "600022912007");
    assert_eq!(cnp::parse_at(&c, REF).unwrap().birth_date, d(2000, 2, 29));
}

#[test]
fn generate_age_range() {
    let mut g = gen().age_range(18, 25).seed(7);
    for _ in 0..1000 {
        let age = cnp::parse_at(&g.generate().unwrap(), REF).unwrap().age;
        assert!((18..=25).contains(&age), "{age}");
    }
}

#[test]
fn generate_century_digit_male_1850() {
    assert_eq!(gen().sex(Sex::Male).birth_date(d(1850, 6, 1)).generate().unwrap().as_bytes()[0], b'3');
}

#[test]
fn generate_century_digit_female_1950() {
    assert_eq!(gen().sex(Sex::Female).birth_date(d(1950, 6, 1)).generate().unwrap().as_bytes()[0], b'2');
}

#[test]
fn generate_century_digit_male_2010() {
    assert_eq!(gen().sex(Sex::Male).birth_date(d(2010, 6, 1)).generate().unwrap().as_bytes()[0], b'5');
}

#[test]
fn generate_century_digit_female_resident_2010() {
    assert_eq!(gen().sex(Sex::Female).birth_date(d(2010, 6, 1)).resident().generate().unwrap().as_bytes()[0], b'8');
}

#[test]
fn generate_defunct_sectors() {
    assert!(cnp::is_valid_at(&gen().birth_date(d(1979, 8, 3)).county("48").generate().unwrap(), REF));
    // Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
    let mut g = gen().county("47").seed(3);
    for _ in 0..200 {
        assert!(cnp::is_valid_at(&g.generate().unwrap(), REF));
    }
    assert!(generate_err(gen().county("47").age_range(0, 30)).contains("Could not generate"));
    assert!(generate_err(gen().birth_date(d(1979, 8, 4)).county("47")).contains("1979-08-03"));
}

#[test]
fn generate_refuses_resident_dates_that_cannot_round_trip() {
    // The second case is a regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
    assert!(generate_err(gen().resident().birth_date(d(1920, 1, 1))).contains("2020-01-01"));
    assert!(generate_err(gen().resident().birth_date(d(1920, 1, 1)).county("47")).contains("2020-01-01"));
}

#[test]
fn generate_rejects_unknown_county() {
    generate_err(gen().county("99"));
}

#[test]
fn generate_rejects_sequence_0() {
    generate_err(gen().sequence(0));
}

#[test]
fn generate_rejects_sequence_1000() {
    generate_err(gen().sequence(1000));
}

#[test]
fn generate_rejects_min_age_above_max_age() {
    generate_err(gen().age_range(30, 20));
}

#[test]
fn generate_rejects_birth_date_after_reference_date() {
    generate_err(gen().birth_date(d(2030, 1, 1)));
}

#[test]
fn generate_rejects_birth_year_before_1800() {
    generate_err(Generator::new().birth_date(d(1799, 12, 31)).reference_date(d(1850, 1, 1)));
}

#[test]
fn generate_rejects_an_impossible_birth_date() {
    // The other languages pass an unknown sex here; a Rust enum cannot hold one,
    // so this checks a Date built by hand that does not exist.
    generate_err(gen().birth_date(Date { year: 2001, month: 2, day: 29 }));
}
