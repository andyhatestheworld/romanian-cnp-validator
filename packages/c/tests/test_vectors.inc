/* AUTO-GENERATED from spec/test-vectors.json by scripts/generate.py. Do not edit by hand. */
/* Include after defining struct valid_vector and struct invalid_vector (see test_vectors.h). */

static const cnp_date VECTORS_REFERENCE_DATE = {2026, 12, 1};

static const struct valid_vector VALID_VECTORS[] = {
    {"1900101120013", "S=1: male born 1900-1999", CNP_SEX_MALE, {1990, 1, 1}, false, false, "12", 1},
    {"2851231431232", "S=2: female, 31 Dec 1985, Bucharest Sector 3", CNP_SEX_FEMALE, {1985, 12, 31}, false, false, "43", 123},
    {"3800504010011", "S=3: male born in the 1800s", CNP_SEX_MALE, {1880, 5, 4}, false, false, "01", 1},
    {"4991231529990", "S=4: female born in the 1800s, Giurgiu", CNP_SEX_FEMALE, {1899, 12, 31}, false, false, "52", 999},
    {"5000229400502", "S=5: male, leap day 2000 (2000 IS a leap year)", CNP_SEX_MALE, {2000, 2, 29}, false, false, "40", 50},
    {"6240615700018", "S=6: female, county code 70 (SIIEASC, 2024+)", CNP_SEX_FEMALE, {2024, 6, 15}, false, false, "70", 1},
    {"1600801700012", "code 70 accepted for older birth dates too (re-issued CNPs)", CNP_SEX_MALE, {1960, 8, 1}, false, false, "70", 1},
    {"1790803470015", "Sector 7 (defunct) - born before 4 Aug 1979", CNP_SEX_MALE, {1979, 8, 3}, false, false, "47", 1},
    {"2700101480028", "Sector 8 (defunct) - born before 4 Aug 1979", CNP_SEX_FEMALE, {1970, 1, 1}, false, false, "48", 2},
    {"7850305123450", "S=7: male foreign resident, century inferred (2085 is future -> 1985)", CNP_SEX_MALE, {1985, 3, 5}, true, true, "12", 345},
    {"8100710400019", "S=8: female foreign resident, century inferred (2010 is past -> 2010)", CNP_SEX_FEMALE, {2010, 7, 10}, true, true, "40", 1},
    {"8261202400017", "S=8: resident, 2026-12-02 would be after referenceDate -> previous century (1926)", CNP_SEX_FEMALE, {1926, 12, 2}, true, true, "40", 1},
    {"8261201400014", "S=8: resident, same day as referenceDate -> current century", CNP_SEX_FEMALE, {2026, 12, 1}, true, true, "40", 1},
    {"1900101120031", "control digit edge case: remainder 10 becomes 1", CNP_SEX_MALE, {1990, 1, 1}, false, false, "12", 3},
};

static const struct invalid_vector INVALID_VECTORS[] = {
    {"", "empty string", "INVALID_LENGTH"},
    {"190010112001", "12 digits", "INVALID_LENGTH"},
    {"19001011200130", "14 digits", "INVALID_LENGTH"},
    {" 900101120013", "leading whitespace is not trimmed", "NON_DIGIT"},
    {"19001011200A1", "letter inside", "NON_DIGIT"},
    {"1900-01-12001", "separators are not accepted", "NON_DIGIT"},
    {"0900101120011", "S=0 does not exist", "INVALID_SEX_DIGIT"},
    {"9900101120018", "S=9 is an ANAF fiscal number (NIF), not a CNP", "NIF_NOT_CNP"},
    {"1901301120011", "month 13", "INVALID_DATE"},
    {"1900001120011", "month 00", "INVALID_DATE"},
    {"1900100120010", "day 00", "INVALID_DATE"},
    {"1900431120010", "31 April", "INVALID_DATE"},
    {"1000229120012", "29 Feb 1900 (1900 is NOT a leap year)", "INVALID_DATE"},
    {"3000229120016", "29 Feb 1800 (1800 is NOT a leap year)", "INVALID_DATE"},
    {"1900229120011", "29 Feb 1990", "INVALID_DATE"},
    {"5270101120013", "born 2027-01-01, after referenceDate", "FUTURE_DATE"},
    {"5261202120012", "born the day after referenceDate", "FUTURE_DATE"},
    {"1900101000014", "county 00", "INVALID_COUNTY"},
    {"1900101490018", "county 49", "INVALID_COUNTY"},
    {"1900101500017", "county 50", "INVALID_COUNTY"},
    {"1900101530019", "county 53", "INVALID_COUNTY"},
    {"1900101690017", "county 69", "INVALID_COUNTY"},
    {"1900101710013", "county 71", "INVALID_COUNTY"},
    {"1900101990010", "county 99", "INVALID_COUNTY"},
    {"1790804470018", "Sector 7 after 4 Aug 1979", "COUNTY_NOT_VALID_FOR_DATE"},
    {"2850101480017", "Sector 8 in 1985", "COUNTY_NOT_VALID_FOR_DATE"},
    {"1900101120005", "sequence 000", "INVALID_SEQUENCE"},
    {"1900101120014", "wrong control digit", "INVALID_CONTROL_DIGIT"},
};
