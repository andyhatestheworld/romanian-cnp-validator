// AUTO-GENERATED from spec/test-vectors.json by scripts/generate.py. Do not edit by hand.
package io.github.andyhatestheworld.cnp;

import java.time.LocalDate;
import java.util.List;

final class TestVectors {
    record Valid(String cnp, String description, Sex sex, LocalDate birthDate, boolean centuryInferred,
                 boolean resident, String countyCode, int sequence) {
    }

    record Invalid(String cnp, String description, CnpError error) {
    }

    static final LocalDate REFERENCE_DATE = LocalDate.of(2026, 12, 1);

    static final List<Valid> VALID = List.of(
        new Valid("1900101120013", "S=1: male born 1900-1999", Sex.MALE, LocalDate.of(1990, 1, 1), false, false, "12", 1),
        new Valid("2851231431232", "S=2: female, 31 Dec 1985, Bucharest Sector 3", Sex.FEMALE, LocalDate.of(1985, 12, 31), false, false, "43", 123),
        new Valid("3800504010011", "S=3: male born in the 1800s", Sex.MALE, LocalDate.of(1880, 5, 4), false, false, "01", 1),
        new Valid("4991231529990", "S=4: female born in the 1800s, Giurgiu", Sex.FEMALE, LocalDate.of(1899, 12, 31), false, false, "52", 999),
        new Valid("5000229400502", "S=5: male, leap day 2000 (2000 IS a leap year)", Sex.MALE, LocalDate.of(2000, 2, 29), false, false, "40", 50),
        new Valid("6240615700018", "S=6: female, county code 70 (SIIEASC, 2024+)", Sex.FEMALE, LocalDate.of(2024, 6, 15), false, false, "70", 1),
        new Valid("1600801700012", "code 70 accepted for older birth dates too (re-issued CNPs)", Sex.MALE, LocalDate.of(1960, 8, 1), false, false, "70", 1),
        new Valid("1790803470015", "Sector 7 (defunct) - born before 4 Aug 1979", Sex.MALE, LocalDate.of(1979, 8, 3), false, false, "47", 1),
        new Valid("2700101480028", "Sector 8 (defunct) - born before 4 Aug 1979", Sex.FEMALE, LocalDate.of(1970, 1, 1), false, false, "48", 2),
        new Valid("7850305123450", "S=7: male foreign resident, century inferred (2085 is future -> 1985)", Sex.MALE, LocalDate.of(1985, 3, 5), true, true, "12", 345),
        new Valid("8100710400019", "S=8: female foreign resident, century inferred (2010 is past -> 2010)", Sex.FEMALE, LocalDate.of(2010, 7, 10), true, true, "40", 1),
        new Valid("8261202400017", "S=8: resident, 2026-12-02 would be after referenceDate -> previous century (1926)", Sex.FEMALE, LocalDate.of(1926, 12, 2), true, true, "40", 1),
        new Valid("8261201400014", "S=8: resident, same day as referenceDate -> current century", Sex.FEMALE, LocalDate.of(2026, 12, 1), true, true, "40", 1),
        new Valid("1900101120031", "control digit edge case: remainder 10 becomes 1", Sex.MALE, LocalDate.of(1990, 1, 1), false, false, "12", 3)
    );

    static final List<Invalid> INVALID = List.of(
        new Invalid("", "empty string", CnpError.INVALID_LENGTH),
        new Invalid("190010112001", "12 digits", CnpError.INVALID_LENGTH),
        new Invalid("19001011200130", "14 digits", CnpError.INVALID_LENGTH),
        new Invalid(" 900101120013", "leading whitespace is not trimmed", CnpError.NON_DIGIT),
        new Invalid("19001011200A1", "letter inside", CnpError.NON_DIGIT),
        new Invalid("1900-01-12001", "separators are not accepted", CnpError.NON_DIGIT),
        new Invalid("0900101120011", "S=0 does not exist", CnpError.INVALID_SEX_DIGIT),
        new Invalid("9900101120018", "S=9 is an ANAF fiscal number (NIF), not a CNP", CnpError.NIF_NOT_CNP),
        new Invalid("1901301120011", "month 13", CnpError.INVALID_DATE),
        new Invalid("1900001120011", "month 00", CnpError.INVALID_DATE),
        new Invalid("1900100120010", "day 00", CnpError.INVALID_DATE),
        new Invalid("1900431120010", "31 April", CnpError.INVALID_DATE),
        new Invalid("1000229120012", "29 Feb 1900 (1900 is NOT a leap year)", CnpError.INVALID_DATE),
        new Invalid("3000229120016", "29 Feb 1800 (1800 is NOT a leap year)", CnpError.INVALID_DATE),
        new Invalid("1900229120011", "29 Feb 1990", CnpError.INVALID_DATE),
        new Invalid("5270101120013", "born 2027-01-01, after referenceDate", CnpError.FUTURE_DATE),
        new Invalid("5261202120012", "born the day after referenceDate", CnpError.FUTURE_DATE),
        new Invalid("1900101000014", "county 00", CnpError.INVALID_COUNTY),
        new Invalid("1900101490018", "county 49", CnpError.INVALID_COUNTY),
        new Invalid("1900101500017", "county 50", CnpError.INVALID_COUNTY),
        new Invalid("1900101530019", "county 53", CnpError.INVALID_COUNTY),
        new Invalid("1900101690017", "county 69", CnpError.INVALID_COUNTY),
        new Invalid("1900101710013", "county 71", CnpError.INVALID_COUNTY),
        new Invalid("1900101990010", "county 99", CnpError.INVALID_COUNTY),
        new Invalid("1790804470018", "Sector 7 after 4 Aug 1979", CnpError.COUNTY_NOT_VALID_FOR_DATE),
        new Invalid("2850101480017", "Sector 8 in 1985", CnpError.COUNTY_NOT_VALID_FOR_DATE),
        new Invalid("1900101120005", "sequence 000", CnpError.INVALID_SEQUENCE),
        new Invalid("1900101120014", "wrong control digit", CnpError.INVALID_CONTROL_DIGIT)
    );

    private TestVectors() {
    }
}
