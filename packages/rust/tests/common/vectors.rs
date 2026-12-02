// AUTO-GENERATED from spec/test-vectors.json by scripts/generate.py. Do not edit by hand.

#![allow(dead_code)]

use romanian_cnp_validator::{Date, Sex};

pub struct Valid {
    pub cnp: &'static str,
    pub description: &'static str,
    pub sex: Sex,
    pub birth_date: Date,
    pub century_inferred: bool,
    pub resident: bool,
    pub county_code: &'static str,
    pub sequence: u16,
}

pub struct Invalid {
    pub cnp: &'static str,
    pub description: &'static str,
    pub error: &'static str,
}

#[rustfmt::skip]
pub const REFERENCE_DATE: Date = Date { year: 2026, month: 12, day: 1 };

#[rustfmt::skip]
pub const VALID: &[Valid] = &[
    Valid {
        cnp: "1900101120013",
        description: "S=1: male born 1900-1999",
        sex: Sex::Male,
        birth_date: Date { year: 1990, month: 1, day: 1 },
        century_inferred: false,
        resident: false,
        county_code: "12",
        sequence: 1,
    },
    Valid {
        cnp: "2851231431232",
        description: "S=2: female, 31 Dec 1985, Bucharest Sector 3",
        sex: Sex::Female,
        birth_date: Date { year: 1985, month: 12, day: 31 },
        century_inferred: false,
        resident: false,
        county_code: "43",
        sequence: 123,
    },
    Valid {
        cnp: "3800504010011",
        description: "S=3: male born in the 1800s",
        sex: Sex::Male,
        birth_date: Date { year: 1880, month: 5, day: 4 },
        century_inferred: false,
        resident: false,
        county_code: "01",
        sequence: 1,
    },
    Valid {
        cnp: "4991231529990",
        description: "S=4: female born in the 1800s, Giurgiu",
        sex: Sex::Female,
        birth_date: Date { year: 1899, month: 12, day: 31 },
        century_inferred: false,
        resident: false,
        county_code: "52",
        sequence: 999,
    },
    Valid {
        cnp: "5000229400502",
        description: "S=5: male, leap day 2000 (2000 IS a leap year)",
        sex: Sex::Male,
        birth_date: Date { year: 2000, month: 2, day: 29 },
        century_inferred: false,
        resident: false,
        county_code: "40",
        sequence: 50,
    },
    Valid {
        cnp: "6240615700018",
        description: "S=6: female, county code 70 (SIIEASC, 2024+)",
        sex: Sex::Female,
        birth_date: Date { year: 2024, month: 6, day: 15 },
        century_inferred: false,
        resident: false,
        county_code: "70",
        sequence: 1,
    },
    Valid {
        cnp: "1600801700012",
        description: "code 70 accepted for older birth dates too (re-issued CNPs)",
        sex: Sex::Male,
        birth_date: Date { year: 1960, month: 8, day: 1 },
        century_inferred: false,
        resident: false,
        county_code: "70",
        sequence: 1,
    },
    Valid {
        cnp: "1790803470015",
        description: "Sector 7 (defunct) - born before 4 Aug 1979",
        sex: Sex::Male,
        birth_date: Date { year: 1979, month: 8, day: 3 },
        century_inferred: false,
        resident: false,
        county_code: "47",
        sequence: 1,
    },
    Valid {
        cnp: "2700101480028",
        description: "Sector 8 (defunct) - born before 4 Aug 1979",
        sex: Sex::Female,
        birth_date: Date { year: 1970, month: 1, day: 1 },
        century_inferred: false,
        resident: false,
        county_code: "48",
        sequence: 2,
    },
    Valid {
        cnp: "7850305123450",
        description: "S=7: male foreign resident, century inferred (2085 is future -> 1985)",
        sex: Sex::Male,
        birth_date: Date { year: 1985, month: 3, day: 5 },
        century_inferred: true,
        resident: true,
        county_code: "12",
        sequence: 345,
    },
    Valid {
        cnp: "8100710400019",
        description: "S=8: female foreign resident, century inferred (2010 is past -> 2010)",
        sex: Sex::Female,
        birth_date: Date { year: 2010, month: 7, day: 10 },
        century_inferred: true,
        resident: true,
        county_code: "40",
        sequence: 1,
    },
    Valid {
        cnp: "8261202400017",
        description: "S=8: resident, 2026-12-02 would be after referenceDate -> previous century (1926)",
        sex: Sex::Female,
        birth_date: Date { year: 1926, month: 12, day: 2 },
        century_inferred: true,
        resident: true,
        county_code: "40",
        sequence: 1,
    },
    Valid {
        cnp: "8261201400014",
        description: "S=8: resident, same day as referenceDate -> current century",
        sex: Sex::Female,
        birth_date: Date { year: 2026, month: 12, day: 1 },
        century_inferred: true,
        resident: true,
        county_code: "40",
        sequence: 1,
    },
    Valid {
        cnp: "1900101120031",
        description: "control digit edge case: remainder 10 becomes 1",
        sex: Sex::Male,
        birth_date: Date { year: 1990, month: 1, day: 1 },
        century_inferred: false,
        resident: false,
        county_code: "12",
        sequence: 3,
    },
];

#[rustfmt::skip]
pub const INVALID: &[Invalid] = &[
    Invalid {
        cnp: "",
        description: "empty string",
        error: "INVALID_LENGTH",
    },
    Invalid {
        cnp: "190010112001",
        description: "12 digits",
        error: "INVALID_LENGTH",
    },
    Invalid {
        cnp: "19001011200130",
        description: "14 digits",
        error: "INVALID_LENGTH",
    },
    Invalid {
        cnp: " 900101120013",
        description: "leading whitespace is not trimmed",
        error: "NON_DIGIT",
    },
    Invalid {
        cnp: "19001011200A1",
        description: "letter inside",
        error: "NON_DIGIT",
    },
    Invalid {
        cnp: "1900-01-12001",
        description: "separators are not accepted",
        error: "NON_DIGIT",
    },
    Invalid {
        cnp: "0900101120011",
        description: "S=0 does not exist",
        error: "INVALID_SEX_DIGIT",
    },
    Invalid {
        cnp: "9900101120018",
        description: "S=9 is an ANAF fiscal number (NIF), not a CNP",
        error: "NIF_NOT_CNP",
    },
    Invalid {
        cnp: "1901301120011",
        description: "month 13",
        error: "INVALID_DATE",
    },
    Invalid {
        cnp: "1900001120011",
        description: "month 00",
        error: "INVALID_DATE",
    },
    Invalid {
        cnp: "1900100120010",
        description: "day 00",
        error: "INVALID_DATE",
    },
    Invalid {
        cnp: "1900431120010",
        description: "31 April",
        error: "INVALID_DATE",
    },
    Invalid {
        cnp: "1000229120012",
        description: "29 Feb 1900 (1900 is NOT a leap year)",
        error: "INVALID_DATE",
    },
    Invalid {
        cnp: "3000229120016",
        description: "29 Feb 1800 (1800 is NOT a leap year)",
        error: "INVALID_DATE",
    },
    Invalid {
        cnp: "1900229120011",
        description: "29 Feb 1990",
        error: "INVALID_DATE",
    },
    Invalid {
        cnp: "5270101120013",
        description: "born 2027-01-01, after referenceDate",
        error: "FUTURE_DATE",
    },
    Invalid {
        cnp: "5261202120012",
        description: "born the day after referenceDate",
        error: "FUTURE_DATE",
    },
    Invalid {
        cnp: "1900101000014",
        description: "county 00",
        error: "INVALID_COUNTY",
    },
    Invalid {
        cnp: "1900101490018",
        description: "county 49",
        error: "INVALID_COUNTY",
    },
    Invalid {
        cnp: "1900101500017",
        description: "county 50",
        error: "INVALID_COUNTY",
    },
    Invalid {
        cnp: "1900101530019",
        description: "county 53",
        error: "INVALID_COUNTY",
    },
    Invalid {
        cnp: "1900101690017",
        description: "county 69",
        error: "INVALID_COUNTY",
    },
    Invalid {
        cnp: "1900101710013",
        description: "county 71",
        error: "INVALID_COUNTY",
    },
    Invalid {
        cnp: "1900101990010",
        description: "county 99",
        error: "INVALID_COUNTY",
    },
    Invalid {
        cnp: "1790804470018",
        description: "Sector 7 after 4 Aug 1979",
        error: "COUNTY_NOT_VALID_FOR_DATE",
    },
    Invalid {
        cnp: "2850101480017",
        description: "Sector 8 in 1985",
        error: "COUNTY_NOT_VALID_FOR_DATE",
    },
    Invalid {
        cnp: "1900101120005",
        description: "sequence 000",
        error: "INVALID_SEQUENCE",
    },
    Invalid {
        cnp: "1900101120014",
        description: "wrong control digit",
        error: "INVALID_CONTROL_DIGIT",
    },
];
