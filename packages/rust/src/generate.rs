use std::fmt;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

use crate::counties::COUNTIES;
use crate::{compute_control_digit, get_county, infer_resident_year, parse_at, County, Date, Sex};

const MAX_ATTEMPTS: usize = 1000;
const MIN_BIRTH: Date = Date { year: 1800, month: 1, day: 1 };

/// Why [`Generator::generate`] could not produce a CNP: the options are invalid
/// or contradictory. The text explains which.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GenerateError(pub String);

impl fmt::Display for GenerateError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for GenerateError {}

/// Builds valid CNPs from preferences. Everything you do not set is random.
///
/// ```
/// use romanian_cnp_validator::{Generator, Sex};
///
/// let cnp = Generator::new().sex(Sex::Female).age_range(18, 30).county("12").generate().unwrap();
/// let same = Generator::new().seed(42).generate().unwrap() == Generator::new().seed(42).generate().unwrap();
/// assert!(same);
/// ```
///
/// Generated numbers are structurally valid and may belong to a real person:
/// use them for tests and mock data only.
#[derive(Clone, Debug)]
pub struct Generator {
    sex: Option<Sex>,
    birth_date: Option<Date>,
    min_age: i32,
    max_age: i32,
    county: Option<String>,
    resident: bool,
    sequence: Option<i32>,
    reference: Option<Date>,
    state: u64,
}

impl Default for Generator {
    fn default() -> Self {
        Self::new()
    }
}

impl Generator {
    /// Everything random, ages 0 to 100, seeded from the clock.
    pub fn new() -> Self {
        static COUNTER: AtomicU64 = AtomicU64::new(0);
        let nanos = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_nanos() as u64).unwrap_or(0);
        Generator {
            sex: None,
            birth_date: None,
            min_age: 0,
            max_age: 100,
            county: None,
            resident: false,
            sequence: None,
            reference: None,
            state: nanos ^ COUNTER.fetch_add(0x9E37_79B9_7F4A_7C15, Ordering::Relaxed),
        }
    }

    /// Fixes the sex. Default: random.
    pub fn sex(mut self, sex: Sex) -> Self {
        self.sex = Some(sex);
        self
    }

    /// Fixes the birth date. Overrides [`Generator::age_range`].
    pub fn birth_date(mut self, date: Date) -> Self {
        self.birth_date = Some(date);
        self
    }

    /// Limits the age in full years at the reference date. Default: 0 to 100.
    pub fn age_range(mut self, min_age: i32, max_age: i32) -> Self {
        self.min_age = min_age;
        self.max_age = max_age;
        self
    }

    /// Fixes the two-digit JJ code, e.g. "12" for Cluj. Default: a random code
    /// valid for the birth date (never "70").
    pub fn county(mut self, code: &str) -> Self {
        self.county = Some(code.to_string());
        self
    }

    /// Generates a foreign-resident CNP (S = 7/8).
    pub fn resident(mut self) -> Self {
        self.resident = true;
        self
    }

    /// Fixes NNN (1 to 999). Default: random.
    pub fn sequence(mut self, sequence: i32) -> Self {
        self.sequence = Some(sequence);
        self
    }

    /// The "today" used for ages. Default: today (UTC).
    pub fn reference_date(mut self, date: Date) -> Self {
        self.reference = Some(date);
        self
    }

    /// Seeds the built-in generator (SplitMix64) for reproducible mock data.
    pub fn seed(mut self, seed: u64) -> Self {
        self.state = seed;
        self
    }

    fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Uniform integer in `[min, max]` (rejection sampling, no modulo bias).
    fn range(&mut self, min: i64, max: i64) -> i64 {
        let span = (max - min) as u64 + 1;
        let limit = u64::MAX - u64::MAX % span;
        loop {
            let x = self.next_u64();
            if x < limit {
                return min + (x % span) as i64;
            }
        }
    }

    /// Builds one CNP. Call it again for more: the random state moves on.
    pub fn generate(&mut self) -> Result<String, GenerateError> {
        let fail = |message: String| Err(GenerateError(message));
        let reference = self.reference.unwrap_or_else(Date::today_utc);
        let sex = match self.sex {
            Some(s) => s,
            None => {
                if self.range(0, 1) == 0 {
                    Sex::Male
                } else {
                    Sex::Female
                }
            }
        };
        if !(0..=300).contains(&self.min_age) {
            return fail(format!("min_age must be an integer between 0 and 300, got {}", self.min_age));
        }
        if self.max_age < self.min_age || self.max_age > 300 {
            return fail(format!("max_age must be an integer between {} and 300, got {}", self.min_age, self.max_age));
        }
        if let Some(n) = self.sequence {
            if !(1..=999).contains(&n) {
                return fail(format!("sequence must be an integer between 1 and 999, got {n}"));
            }
        }
        let fixed_county: Option<&'static County> = match &self.county {
            None => None,
            Some(code) => match get_county(code) {
                Some(c) => Some(c),
                None => return fail(format!("Unknown county code {code:?}")),
            },
        };
        if let Some(birth) = self.birth_date {
            if Date::new(birth.year, birth.month, birth.day).is_none() {
                return fail(format!("birth_date {birth} is not a real date"));
            }
            if birth > reference {
                return fail("birth_date is after the reference date".to_string());
            }
        }

        // Some combinations only fit some dates (foreign residents carry no century,
        // sectors 47/48 stopped in 1979): random dates are simply drawn again.
        for _ in 0..MAX_ATTEMPTS {
            let birth = match self.birth_date {
                Some(d) => d,
                None => self.random_birth_date(reference)?,
            };
            let offset = if sex == Sex::Male { 1 } else { 2 };
            let s = if self.resident {
                6 + offset
            } else {
                match birth.year {
                    1800..=1899 => 2 + offset,
                    1900..=1999 => offset,
                    2000..=2099 => 4 + offset,
                    y => return fail(format!("A CNP can only encode birth years 1800-2099, got {y}")),
                }
            };

            if self.resident {
                let inferred =
                    infer_resident_year(birth.year % 100, i32::from(birth.month), i32::from(birth.day), reference);
                if inferred != birth.year {
                    if self.birth_date.is_none() {
                        continue;
                    }
                    return fail(format!(
                        "Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates from the last \
                         100 years can be represented: {birth} would read back as {inferred:04}-{:02}-{:02}.",
                        birth.month, birth.day
                    ));
                }
            }

            let jj = match fixed_county {
                Some(c) => c,
                None => {
                    let eligible: Vec<&County> =
                        COUNTIES.iter().filter(|c| c.code != "70" && c.valid_for(birth)).collect();
                    eligible[self.range(0, eligible.len() as i64 - 1) as usize]
                }
            };
            if !jj.valid_for(birth) {
                if self.birth_date.is_none() {
                    continue; // random date too recent for this county: draw another one
                }
                return fail(format!(
                    "County code {} ({}) is only valid for births up to {}",
                    jj.code,
                    jj.name,
                    jj.valid_until.map(|d| d.to_string()).unwrap_or_default()
                ));
            }

            let nnn = match self.sequence {
                Some(n) => n,
                None => self.range(1, 999) as i32,
            };
            let first12 = format!("{s}{:02}{:02}{:02}{}{nnn:03}", birth.year % 100, birth.month, birth.day, jj.code);
            let control = compute_control_digit(&first12).expect("12 digits");
            let cnp = format!("{first12}{control}");

            // Safety net: never hand out a number that our own validator rejects.
            match parse_at(&cnp, reference) {
                Ok(info) if info.birth_date == birth => return Ok(cnp),
                _ => panic!("internal error: generated an invalid CNP ({cnp}); please report this"),
            }
        }
        fail("Could not generate a CNP that fits the requested age range, county and resident status".to_string())
    }

    /// A random birth date whose age at `reference` is within the age range.
    fn random_birth_date(&mut self, reference: Date) -> Result<Date, GenerateError> {
        let latest = reference.minus_years(self.min_age).to_days();
        let earliest = (reference.minus_years(self.max_age + 1).to_days() + 1).max(MIN_BIRTH.to_days());
        if earliest > latest {
            return Err(GenerateError("No birth date in 1800-01-01 or later fits the requested age range".to_string()));
        }
        Ok(Date::from_days(self.range(earliest, latest)))
    }
}
