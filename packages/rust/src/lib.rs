//! Validate, parse and generate Romanian personal numeric codes (CNP).
//!
//! ```
//! use romanian_cnp_validator as cnp;
//!
//! assert!(cnp::is_valid("1900101120013"));
//! assert_eq!(cnp::validate("9900101120011").unwrap_err().code(), "NIF_NOT_CNP");
//! assert_eq!(cnp::parse("1900101120013").unwrap().county.name, "Cluj");
//! let generated = cnp::Generator::new().sex(cnp::Sex::Female).age_range(18, 30).generate().unwrap();
//! assert!(cnp::is_valid(&generated));
//! ```
//!
//! The `*_at` functions take a reference date: the "today" used to reject future
//! birth dates, compute ages and infer the century of foreign residents. The
//! others use today's date in UTC.
//!
//! Every rule is backed by an official source; see the repository README.

mod counties;
mod date;
mod generate;

use std::fmt;

pub use date::{Date, DateParseError};
pub use generate::{GenerateError, Generator};

use counties::COUNTIES;
use date::is_real_date;

/// The "magic number": the weights applied to the first 12 digits.
pub const CONTROL_KEY: &str = "279146358279";

/// Sex encoded in the first digit (S).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Sex {
    /// S = 1, 3, 5 or 7.
    Male,
    /// S = 2, 4, 6 or 8.
    Female,
}

impl fmt::Display for Sex {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Sex::Male => "male",
            Sex::Female => "female",
        })
    }
}

/// What a JJ code refers to.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum CountyType {
    /// One of the 41 counties.
    County,
    /// Bucharest as a whole (40).
    Municipality,
    /// A Bucharest sector (41 to 48).
    Sector,
    /// The single national code 70.
    National,
}

impl fmt::Display for CountyType {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            CountyType::County => "county",
            CountyType::Municipality => "municipality",
            CountyType::Sector => "sector",
            CountyType::National => "national",
        })
    }
}

/// One entry of the JJ (county) table.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct County {
    /// Two-digit code, exactly as it appears in the CNP ("01", "41", "70").
    pub code: &'static str,
    /// Romanian name with correct diacritics.
    pub name: &'static str,
    /// ISO 3166-2 subdivision code, `None` for the national code 70.
    pub iso3166_2: Option<&'static str>,
    /// What the code refers to.
    pub county_type: CountyType,
    /// Last birth date (inclusive) for which the code can appear, `None` if open-ended.
    pub valid_until: Option<Date>,
}

impl County {
    fn valid_for(&self, birth: Date) -> bool {
        self.valid_until.map_or(true, |until| birth <= until)
    }
}

/// Everything a valid CNP encodes.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Info {
    /// The CNP itself.
    pub cnp: String,
    /// Sex encoded in the first digit.
    pub sex: Sex,
    /// The birth date.
    pub birth_date: Date,
    /// Full years at the reference date.
    pub age: u32,
    /// True for foreign residents (S = 7/8): the CNP does not encode the century,
    /// so the year is the most recent one that is not in the future.
    pub century_inferred: bool,
    /// True when S is 7 or 8 (foreign citizen residing in Romania).
    pub resident: bool,
    /// The JJ entry.
    pub county: &'static County,
    /// NNN, 1 to 999.
    pub sequence: u16,
    /// C, 0 to 9.
    pub control_digit: u8,
}

/// Why a CNP was rejected. The checks run in this order.
/// [`CnpError::code`] is the code shared by every language package.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum CnpError {
    /// Exists for parity with the other packages; a Rust `&str` is always a
    /// string, so this crate never returns it.
    NotAString,
    /// Not exactly 13 characters.
    InvalidLength,
    /// Something other than the digits 0-9.
    NonDigit,
    /// The first digit is 0.
    InvalidSexDigit,
    /// The first digit is 9: an ANAF fiscal number (NIF), not a CNP.
    NifNotCnp,
    /// YYMMDD is not a real calendar date.
    InvalidDate,
    /// The birth date is after the reference date.
    FutureDate,
    /// JJ is not a known code.
    InvalidCounty,
    /// Bucharest sector 7 or 8 for someone born after they were abolished.
    CountyNotValidForDate,
    /// NNN is 000.
    InvalidSequence,
    /// The last digit does not match the checksum.
    InvalidControlDigit,
}

impl CnpError {
    /// The code shared by every language package, e.g. `"INVALID_DATE"`.
    pub fn code(&self) -> &'static str {
        match self {
            CnpError::NotAString => "NOT_A_STRING",
            CnpError::InvalidLength => "INVALID_LENGTH",
            CnpError::NonDigit => "NON_DIGIT",
            CnpError::InvalidSexDigit => "INVALID_SEX_DIGIT",
            CnpError::NifNotCnp => "NIF_NOT_CNP",
            CnpError::InvalidDate => "INVALID_DATE",
            CnpError::FutureDate => "FUTURE_DATE",
            CnpError::InvalidCounty => "INVALID_COUNTY",
            CnpError::CountyNotValidForDate => "COUNTY_NOT_VALID_FOR_DATE",
            CnpError::InvalidSequence => "INVALID_SEQUENCE",
            CnpError::InvalidControlDigit => "INVALID_CONTROL_DIGIT",
        }
    }

    /// Human-readable explanation.
    pub fn message(&self) -> &'static str {
        match self {
            CnpError::NotAString => "A CNP must be passed as a string.",
            CnpError::InvalidLength => "A CNP has exactly 13 digits.",
            CnpError::NonDigit => "A CNP contains only the digits 0-9 (no spaces or separators).",
            CnpError::InvalidSexDigit => "The first digit (S) must be between 1 and 8.",
            CnpError::NifNotCnp => {
                "A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP."
            }
            CnpError::InvalidDate => "Digits 2-7 (YYMMDD) are not a real calendar date.",
            CnpError::FutureDate => "The birth date is in the future.",
            CnpError::InvalidCounty => "Digits 8-9 (JJ) are not a known county code.",
            CnpError::CountyNotValidForDate => "This county code was no longer in use on the encoded birth date.",
            CnpError::InvalidSequence => "Digits 10-12 (NNN) must be between 001 and 999.",
            CnpError::InvalidControlDigit => "The control digit (last digit) does not match.",
        }
    }
}

impl fmt::Display for CnpError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}: {}", self.code(), self.message())
    }
}

impl std::error::Error for CnpError {}

/// The full JJ table.
pub fn counties() -> &'static [County] {
    &COUNTIES
}

/// Looks up a JJ code ("01" to "52", "70").
pub fn get_county(code: &str) -> Option<&'static County> {
    COUNTIES.iter().find(|c| c.code == code)
}

/// Control digit (C) for the first 12 digits: multiply each digit by its weight
/// in 279146358279, add everything up, take the remainder of the division by 11;
/// a remainder of 10 becomes 1. `None` unless `first12` is exactly 12 digits.
pub fn compute_control_digit(first12: &str) -> Option<u8> {
    let b = first12.as_bytes();
    if b.len() != 12 || !b.iter().all(u8::is_ascii_digit) {
        return None;
    }
    let sum: u32 = b.iter().zip(CONTROL_KEY.bytes()).map(|(d, w)| u32::from(d - b'0') * u32::from(w - b'0')).sum();
    Some(match sum % 11 {
        10 => 1,
        r => r as u8,
    })
}

/// Validates a CNP against today's date (UTC).
pub fn validate(cnp: &str) -> Result<(), CnpError> {
    validate_at(cnp, Date::today_utc())
}

/// Validates a CNP against a reference date.
pub fn validate_at(cnp: &str, reference: Date) -> Result<(), CnpError> {
    parse_at(cnp, reference).map(|_| ())
}

/// True when `cnp` is a valid Romanian CNP today (UTC).
pub fn is_valid(cnp: &str) -> bool {
    validate(cnp).is_ok()
}

/// True when `cnp` is a valid Romanian CNP at the reference date.
pub fn is_valid_at(cnp: &str, reference: Date) -> bool {
    validate_at(cnp, reference).is_ok()
}

/// Everything a valid CNP encodes, against today's date (UTC).
pub fn parse(cnp: &str) -> Result<Info, CnpError> {
    parse_at(cnp, Date::today_utc())
}

/// Everything a valid CNP encodes, against a reference date.
pub fn parse_at(cnp: &str, reference: Date) -> Result<Info, CnpError> {
    if cnp.len() != 13 {
        // len counts bytes; a multi-byte character can only make a 13-byte string
        // fail the digit check below, never pass it.
        return Err(CnpError::InvalidLength);
    }
    let b = cnp.as_bytes();
    if !b.iter().all(u8::is_ascii_digit) {
        return Err(CnpError::NonDigit);
    }
    let digit = |i: usize| i32::from(b[i] - b'0');
    let two = |i: usize| digit(i) * 10 + digit(i + 1);

    let s = b[0];
    if s == b'9' {
        return Err(CnpError::NifNotCnp);
    }
    if s == b'0' {
        return Err(CnpError::InvalidSexDigit);
    }

    let resident = s == b'7' || s == b'8';
    let sex = if digit(0) % 2 == 1 { Sex::Male } else { Sex::Female };
    let (yy, month, day) = (two(1), two(3), two(5));
    let year = match s {
        b'7' | b'8' => infer_resident_year(yy, month, day, reference),
        b'1' | b'2' => 1900 + yy,
        b'3' | b'4' => 1800 + yy,
        _ => 2000 + yy,
    };

    if !is_real_date(year, month, day) {
        return Err(CnpError::InvalidDate);
    }
    let birth = Date { year, month: month as u8, day: day as u8 };
    if birth > reference {
        return Err(CnpError::FutureDate);
    }

    let county = get_county(&cnp[7..9]).ok_or(CnpError::InvalidCounty)?;
    if !county.valid_for(birth) {
        return Err(CnpError::CountyNotValidForDate);
    }

    let sequence = (digit(9) * 100 + two(10)) as u16;
    if sequence == 0 {
        return Err(CnpError::InvalidSequence);
    }

    let control_digit = b[12] - b'0';
    if compute_control_digit(&cnp[..12]) != Some(control_digit) {
        return Err(CnpError::InvalidControlDigit);
    }

    Ok(Info {
        cnp: cnp.to_string(),
        sex,
        birth_date: birth,
        age: birth.age_at(reference),
        century_inferred: resident,
        resident,
        county,
        sequence,
        control_digit,
    })
}

/// The full year for foreign residents (S = 7/8), whose CNP carries no century:
/// the most recent year ending in `yy` that does not put the birth date after
/// `reference`.
pub(crate) fn infer_resident_year(yy: i32, month: i32, day: i32, reference: Date) -> i32 {
    let base = reference.year - reference.year % 100;
    for year in [base + yy, base - 100 + yy] {
        if is_real_date(year, month, day) && (Date { year, month: month as u8, day: day as u8 }) <= reference {
            return year;
        }
    }
    // Not a real date in either century (e.g. 31 February): the date check reports it.
    base - 100 + yy
}
