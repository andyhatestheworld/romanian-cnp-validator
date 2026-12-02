// AUTO-GENERATED from spec/test-vectors.json by scripts/generate.py. Do not edit by hand.
// Runs the shared test vectors, one test per case.

import XCTest
@testable import RomanianCnpValidator

final class VectorsTests: XCTestCase {
    private let reference = CnpDate(year: 2026, month: 12, day: 1)!

    private func checkValid(_ cnp: String, _ description: String, sex: Sex, birth: String, centuryInferred: Bool,
                            resident: Bool, county: String, sequence: Int) throws {
        XCTAssertNil(Cnp.validationError(cnp, at: reference), description)
        XCTAssertTrue(Cnp.isValid(cnp, at: reference))
        let info = try Cnp.parse(cnp, at: reference)
        XCTAssertEqual(info.sex, sex, description)
        XCTAssertEqual(info.birthDate.description, birth, description)
        XCTAssertEqual(info.centuryInferred, centuryInferred, description)
        XCTAssertEqual(info.resident, resident, description)
        XCTAssertEqual(info.county.code, county, description)
        XCTAssertEqual(info.sequence, sequence, description)
    }

    private func checkInvalid(_ cnp: String, _ description: String, error: String) {
        XCTAssertEqual(Cnp.validationError(cnp, at: reference)?.code, error, description)
        XCTAssertFalse(Cnp.isValid(cnp, at: reference))
        XCTAssertThrowsError(try Cnp.parse(cnp, at: reference))
    }

    func testValid00() throws {
        try checkValid("1900101120013", "S=1: male born 1900-1999", sex: .male, birth: "1990-01-01",
                       centuryInferred: false, resident: false, county: "12", sequence: 1)
    }

    func testValid01() throws {
        try checkValid("2851231431232", "S=2: female, 31 Dec 1985, Bucharest Sector 3", sex: .female, birth: "1985-12-31",
                       centuryInferred: false, resident: false, county: "43", sequence: 123)
    }

    func testValid02() throws {
        try checkValid("3800504010011", "S=3: male born in the 1800s", sex: .male, birth: "1880-05-04",
                       centuryInferred: false, resident: false, county: "01", sequence: 1)
    }

    func testValid03() throws {
        try checkValid("4991231529990", "S=4: female born in the 1800s, Giurgiu", sex: .female, birth: "1899-12-31",
                       centuryInferred: false, resident: false, county: "52", sequence: 999)
    }

    func testValid04() throws {
        try checkValid("5000229400502", "S=5: male, leap day 2000 (2000 IS a leap year)", sex: .male, birth: "2000-02-29",
                       centuryInferred: false, resident: false, county: "40", sequence: 50)
    }

    func testValid05() throws {
        try checkValid("6240615700018", "S=6: female, county code 70 (SIIEASC, 2024+)", sex: .female, birth: "2024-06-15",
                       centuryInferred: false, resident: false, county: "70", sequence: 1)
    }

    func testValid06() throws {
        try checkValid("1600801700012", "code 70 accepted for older birth dates too (re-issued CNPs)", sex: .male, birth: "1960-08-01",
                       centuryInferred: false, resident: false, county: "70", sequence: 1)
    }

    func testValid07() throws {
        try checkValid("1790803470015", "Sector 7 (defunct) - born before 4 Aug 1979", sex: .male, birth: "1979-08-03",
                       centuryInferred: false, resident: false, county: "47", sequence: 1)
    }

    func testValid08() throws {
        try checkValid("2700101480028", "Sector 8 (defunct) - born before 4 Aug 1979", sex: .female, birth: "1970-01-01",
                       centuryInferred: false, resident: false, county: "48", sequence: 2)
    }

    func testValid09() throws {
        try checkValid("7850305123450", "S=7: male foreign resident, century inferred (2085 is future -> 1985)", sex: .male, birth: "1985-03-05",
                       centuryInferred: true, resident: true, county: "12", sequence: 345)
    }

    func testValid10() throws {
        try checkValid("8100710400019", "S=8: female foreign resident, century inferred (2010 is past -> 2010)", sex: .female, birth: "2010-07-10",
                       centuryInferred: true, resident: true, county: "40", sequence: 1)
    }

    func testValid11() throws {
        try checkValid("8261202400017", "S=8: resident, 2026-12-02 would be after referenceDate -> previous century (1926)", sex: .female, birth: "1926-12-02",
                       centuryInferred: true, resident: true, county: "40", sequence: 1)
    }

    func testValid12() throws {
        try checkValid("8261201400014", "S=8: resident, same day as referenceDate -> current century", sex: .female, birth: "2026-12-01",
                       centuryInferred: true, resident: true, county: "40", sequence: 1)
    }

    func testValid13() throws {
        try checkValid("1900101120031", "control digit edge case: remainder 10 becomes 1", sex: .male, birth: "1990-01-01",
                       centuryInferred: false, resident: false, county: "12", sequence: 3)
    }

    func testInvalid00() {
        checkInvalid("", "empty string", error: "INVALID_LENGTH")
    }

    func testInvalid01() {
        checkInvalid("190010112001", "12 digits", error: "INVALID_LENGTH")
    }

    func testInvalid02() {
        checkInvalid("19001011200130", "14 digits", error: "INVALID_LENGTH")
    }

    func testInvalid03() {
        checkInvalid(" 900101120013", "leading whitespace is not trimmed", error: "NON_DIGIT")
    }

    func testInvalid04() {
        checkInvalid("19001011200A1", "letter inside", error: "NON_DIGIT")
    }

    func testInvalid05() {
        checkInvalid("1900-01-12001", "separators are not accepted", error: "NON_DIGIT")
    }

    func testInvalid06() {
        checkInvalid("0900101120011", "S=0 does not exist", error: "INVALID_SEX_DIGIT")
    }

    func testInvalid07() {
        checkInvalid("9900101120018", "S=9 is an ANAF fiscal number (NIF), not a CNP", error: "NIF_NOT_CNP")
    }

    func testInvalid08() {
        checkInvalid("1901301120011", "month 13", error: "INVALID_DATE")
    }

    func testInvalid09() {
        checkInvalid("1900001120011", "month 00", error: "INVALID_DATE")
    }

    func testInvalid10() {
        checkInvalid("1900100120010", "day 00", error: "INVALID_DATE")
    }

    func testInvalid11() {
        checkInvalid("1900431120010", "31 April", error: "INVALID_DATE")
    }

    func testInvalid12() {
        checkInvalid("1000229120012", "29 Feb 1900 (1900 is NOT a leap year)", error: "INVALID_DATE")
    }

    func testInvalid13() {
        checkInvalid("3000229120016", "29 Feb 1800 (1800 is NOT a leap year)", error: "INVALID_DATE")
    }

    func testInvalid14() {
        checkInvalid("1900229120011", "29 Feb 1990", error: "INVALID_DATE")
    }

    func testInvalid15() {
        checkInvalid("5270101120013", "born 2027-01-01, after referenceDate", error: "FUTURE_DATE")
    }

    func testInvalid16() {
        checkInvalid("5261202120012", "born the day after referenceDate", error: "FUTURE_DATE")
    }

    func testInvalid17() {
        checkInvalid("1900101000014", "county 00", error: "INVALID_COUNTY")
    }

    func testInvalid18() {
        checkInvalid("1900101490018", "county 49", error: "INVALID_COUNTY")
    }

    func testInvalid19() {
        checkInvalid("1900101500017", "county 50", error: "INVALID_COUNTY")
    }

    func testInvalid20() {
        checkInvalid("1900101530019", "county 53", error: "INVALID_COUNTY")
    }

    func testInvalid21() {
        checkInvalid("1900101690017", "county 69", error: "INVALID_COUNTY")
    }

    func testInvalid22() {
        checkInvalid("1900101710013", "county 71", error: "INVALID_COUNTY")
    }

    func testInvalid23() {
        checkInvalid("1900101990010", "county 99", error: "INVALID_COUNTY")
    }

    func testInvalid24() {
        checkInvalid("1790804470018", "Sector 7 after 4 Aug 1979", error: "COUNTY_NOT_VALID_FOR_DATE")
    }

    func testInvalid25() {
        checkInvalid("2850101480017", "Sector 8 in 1985", error: "COUNTY_NOT_VALID_FOR_DATE")
    }

    func testInvalid26() {
        checkInvalid("1900101120005", "sequence 000", error: "INVALID_SEQUENCE")
    }

    func testInvalid27() {
        checkInvalid("1900101120014", "wrong control digit", error: "INVALID_CONTROL_DIGIT")
    }
}
