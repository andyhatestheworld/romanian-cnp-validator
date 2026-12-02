use std::fmt;
use std::time::{SystemTime, UNIX_EPOCH};

/// A plain calendar date, free of time zones.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Date {
    /// Full year, e.g. 1985.
    pub year: i32,
    /// 1 to 12.
    pub month: u8,
    /// 1 to 31.
    pub day: u8,
}

/// The error returned by [`Date::parse`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DateParseError(pub String);

impl fmt::Display for DateParseError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "date must be a real date in YYYY-MM-DD format, got {:?}", self.0)
    }
}

impl std::error::Error for DateParseError {}

impl Date {
    /// A date, or `None` if it does not exist (e.g. 29 February 1900).
    pub fn new(year: i32, month: u8, day: u8) -> Option<Date> {
        is_real_date(year, i32::from(month), i32::from(day)).then_some(Date { year, month, day })
    }

    /// Parses a strict `YYYY-MM-DD` string into a real date.
    pub fn parse(text: &str) -> Result<Date, DateParseError> {
        let b = text.as_bytes();
        let fail = || DateParseError(text.to_string());
        if b.len() != 10 || b[4] != b'-' || b[7] != b'-' {
            return Err(fail());
        }
        let num = |range: std::ops::Range<usize>| -> Option<i32> {
            b[range].iter().try_fold(0i32, |acc, &c| c.is_ascii_digit().then(|| acc * 10 + i32::from(c - b'0')))
        };
        let (year, month, day) =
            (num(0..4).ok_or_else(fail)?, num(5..7).ok_or_else(fail)?, num(8..10).ok_or_else(fail)?);
        if !is_real_date(year, month, day) {
            return Err(fail());
        }
        Ok(Date { year, month: month as u8, day: day as u8 })
    }

    /// Today's date in UTC. The standard library has no local time zone; pass
    /// your own reference date to the `*_at` functions if the difference matters.
    pub fn today_utc() -> Date {
        let secs = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
        Date::from_days(secs.div_euclid(86_400))
    }

    /// Days since 1970-01-01 (proleptic Gregorian, H. Hinnant's algorithm).
    pub(crate) fn to_days(self) -> i64 {
        let (m, d) = (i64::from(self.month), i64::from(self.day));
        let y = i64::from(self.year) - i64::from(m <= 2);
        let era = y.div_euclid(400);
        let yoe = y - era * 400;
        let doy = (153 * (m + if m > 2 { -3 } else { 9 }) + 2) / 5 + d - 1;
        let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
        era * 146_097 + doe - 719_468
    }

    pub(crate) fn from_days(z: i64) -> Date {
        let z = z + 719_468;
        let era = z.div_euclid(146_097);
        let doe = z - era * 146_097;
        let yoe = (doe - doe / 1_460 + doe / 36_524 - doe / 146_096) / 365;
        let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
        let mp = (5 * doy + 2) / 153;
        let day = (doy - (153 * mp + 2) / 5 + 1) as u8;
        let month = if mp < 10 { mp + 3 } else { mp - 9 } as u8;
        Date { year: (yoe + era * 400 + i64::from(month <= 2)) as i32, month, day }
    }

    /// The same calendar day `years` earlier; 29 February falls back to 28 February.
    pub(crate) fn minus_years(self, years: i32) -> Date {
        let year = self.year - years;
        let last = days_in_month(year, i32::from(self.month)) as u8;
        Date { year, month: self.month, day: self.day.min(last) }
    }

    /// Full years between `self` (a birth date) and `reference`.
    pub(crate) fn age_at(self, reference: Date) -> u32 {
        let had_birthday = (reference.month, reference.day) >= (self.month, self.day);
        (reference.year - self.year - i32::from(!had_birthday)).max(0) as u32
    }
}

impl fmt::Display for Date {
    /// `YYYY-MM-DD`
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{:04}-{:02}-{:02}", self.year, self.month, self.day)
    }
}

pub(crate) fn is_leap_year(year: i32) -> bool {
    (year % 4 == 0 && year % 100 != 0) || year % 400 == 0
}

pub(crate) fn days_in_month(year: i32, month: i32) -> i32 {
    match month {
        2 if is_leap_year(year) => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        _ => 31,
    }
}

pub(crate) fn is_real_date(year: i32, month: i32, day: i32) -> bool {
    (1..=12).contains(&month) && day >= 1 && day <= days_in_month(year, month)
}
