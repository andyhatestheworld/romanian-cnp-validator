// Mirrors packages/python/tests/test_api.py and the api tests of every other
// package one-to-one: keep the files in sync. One test method per case.
import XCTest
@testable import RomanianCnpValidator

final class ApiTests: XCTestCase {
    private let ref = CnpDate(year: 2026, month: 12, day: 1)!

    private func d(_ y: Int, _ m: Int, _ day: Int) -> CnpDate { CnpDate(year: y, month: m, day: day)! }

    private func options(_ change: (inout GenerateOptions) -> Void = { _ in }) -> GenerateOptions {
        var o = GenerateOptions(referenceDate: ref)
        change(&o)
        return o
    }

    private func generateError(_ o: GenerateOptions, file: StaticString = #filePath, line: UInt = #line) -> String {
        do {
            let cnp = try Cnp.generate(o)
            XCTFail("expected an error, got \(cnp)", file: file, line: line)
            return ""
        } catch {
            return "\(error)"
        }
    }

    // ---- computeControlDigit --------------------------------------------------------

    func testControlDigitAppliesTheWeights() {
        // 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
        XCTAssertEqual(Cnp.controlKey, "279146358279")
        XCTAssertEqual(Cnp.computeControlDigit("190010112001"), 3)
    }

    func testControlDigitRemainder10Becomes1() {
        XCTAssertEqual(Cnp.computeControlDigit("190010112003"), 1)
    }

    func testControlDigitRejects11Digits() { XCTAssertNil(Cnp.computeControlDigit("19001011200")) }
    func testControlDigitRejects13Digits() { XCTAssertNil(Cnp.computeControlDigit("1900101120011")) }
    func testControlDigitRejectsALetter() { XCTAssertNil(Cnp.computeControlDigit("19001011200A")) }
    func testControlDigitRejectsAMultiByteCharacter() { XCTAssertNil(Cnp.computeControlDigit("19001011200\u{103}")) }

    // ---- validate / isValid -------------------------------------------------------------
    // The other languages reject non-strings here. A Swift String is always a string,
    // so these three check the closest thing: the empty string.

    func testRejectsEmptyStringValidationError() { XCTAssertEqual(Cnp.validationError(""), .invalidLength) }
    func testRejectsEmptyStringIsValid() { XCTAssertFalse(Cnp.isValid("")) }
    func testRejectsEmptyStringParse() { XCTAssertThrowsError(try Cnp.parse("")) }

    func testResultHasCodeAndMessage() {
        XCTAssertNil(Cnp.validationError("1900101120013", at: ref))
        let error = Cnp.validationError("1900101120014", at: ref)
        XCTAssertEqual(error, .invalidControlDigit)
        XCTAssertEqual(error?.code, "INVALID_CONTROL_DIGIT")
        XCTAssertTrue(error?.message.contains("control digit") ?? false)
    }

    func testReferenceDateAcceptsCnpDate() {
        XCTAssertTrue(Cnp.isValid("5000229400502", at: d(2026, 12, 1)))
    }

    // The other languages accept a "YYYY-MM-DD" string here and reject malformed ones.
    // In Swift that is CnpDate(iso:), so these four check exactly that.
    func testReferenceDateParseRejects30February() {
        XCTAssertNil(CnpDate(iso: "2026-02-30"))
        XCTAssertNil(CnpDate(year: 2026, month: 2, day: 30))
    }

    func testReferenceDateParseRejectsShortMonth() { XCTAssertNil(CnpDate(iso: "2026-1-1")) }
    func testReferenceDateParseRejectsNoDashes() { XCTAssertNil(CnpDate(iso: "20261201")) }

    func testReferenceDateParseRejectsText() {
        XCTAssertNil(CnpDate(iso: "not a date"))
        XCTAssertEqual(CnpDate(iso: "2026-12-01"), ref)
    }

    func testDefaultReferenceDateIsToday() throws {
        XCTAssertTrue(Cnp.isValid(try Cnp.generate()))
    }

    // ---- parse --------------------------------------------------------------------------

    func testParseReturnsEveryComponent() throws {
        let info = try Cnp.parse("2851231431232", at: ref)
        XCTAssertEqual(info.cnp, "2851231431232")
        XCTAssertEqual(info.sex, .female)
        XCTAssertEqual(info.birthDate, d(1985, 12, 31))
        XCTAssertEqual(info.age, 40)
        XCTAssertFalse(info.centuryInferred)
        XCTAssertFalse(info.resident)
        XCTAssertEqual(info.county, Cnp.county(code: "43"))
        XCTAssertEqual(info.county.name, "Bucure\u{219}ti, Sectorul 3")
        XCTAssertEqual(info.sequence, 123)
        XCTAssertEqual(info.controlDigit, 2)
    }

    func testAgeAroundTheBirthday() throws {
        XCTAssertEqual(try Cnp.parse("1900101120013", at: d(2026, 12, 31)).age, 36)
        XCTAssertEqual(try Cnp.parse("1900101120013", at: d(2027, 1, 1)).age, 37)
    }

    func testNationalCode70() throws {
        let county = try Cnp.parse("6240615700018", at: ref).county
        XCTAssertEqual(county.code, "70")
        XCTAssertEqual(county.type, .national)
        XCTAssertNil(county.iso3166_2)
    }

    func testParseResultIsImmutable() throws {
        // CnpInfo has only `let` properties: two parses of the same CNP are equal values.
        XCTAssertEqual(try Cnp.parse("1900101120013", at: ref), try Cnp.parse("1900101120013", at: ref))
    }

    // ---- counties -------------------------------------------------------------------------

    func testCountyTable() {
        XCTAssertEqual(Cnp.counties.count, 51)
        XCTAssertEqual(Cnp.counties.filter { $0.type == .county }.count, 41)
        XCTAssertEqual(Cnp.county(code: "47")?.validUntil, d(1979, 8, 3))
        XCTAssertNil(Cnp.county(code: "99"))
    }

    func testCountyTableCannotBeModified() {
        var copy = Cnp.counties // arrays are values: this is a copy...
        copy.removeAll()
        XCTAssertEqual(Cnp.counties.count, 51) // ...the table itself is a `let`
    }

    // ---- generate --------------------------------------------------------------------------

    func testGenerateProperty() throws {
        var rng = SplitMix64(seed: 42)
        for i in 0..<5000 {
            let resident = i % 4 == 0
            let sex: Sex = i % 2 == 0 ? .male : .female
            let cnp = try Cnp.generate(options {
                $0.sex = sex
                $0.resident = resident
                $0.maxAge = resident ? 99 : 120
            }, using: &rng)
            let info = try Cnp.parse(cnp, at: ref)
            XCTAssertEqual(info.sex, sex, cnp)
            XCTAssertEqual(info.resident, resident, cnp)
            XCTAssertNotEqual(info.county.code, "70", cnp)
        }
    }

    func testGenerateIsReproducibleWithASeed() throws {
        func run() throws -> [String] {
            var rng = SplitMix64(seed: 7)
            return try (0..<3).map { _ in try Cnp.generate(options(), using: &rng) }
        }
        XCTAssertEqual(try run(), try run())
        XCTAssertEqual(try Cnp.generate(options { $0.seed = 9 }), try Cnp.generate(options { $0.seed = 9 }))
    }

    func testGenerateExactOptions() throws {
        let cnp = try Cnp.generate(options {
            $0.sex = .female
            $0.birthDate = self.d(2000, 2, 29)
            $0.county = "12"
            $0.sequence = 7
        })
        XCTAssertEqual(String(cnp.prefix(12)), "600022912007")
        XCTAssertEqual(try Cnp.parse(cnp, at: ref).birthDate, d(2000, 2, 29))
    }

    func testGenerateAgeRange() throws {
        var rng = SplitMix64(seed: 7)
        for _ in 0..<1000 {
            let age = try Cnp.parse(try Cnp.generate(options { $0.minAge = 18; $0.maxAge = 25 }, using: &rng), at: ref).age
            XCTAssertTrue((18...25).contains(age), "\(age)")
        }
    }

    private func firstDigit(_ sex: Sex, _ year: Int, resident: Bool = false) throws -> Character {
        try Cnp.generate(options {
            $0.sex = sex
            $0.birthDate = self.d(year, 6, 1)
            $0.resident = resident
        }).first!
    }

    func testGenerateCenturyDigitMale1850() throws { XCTAssertEqual(try firstDigit(.male, 1850), "3") }
    func testGenerateCenturyDigitFemale1950() throws { XCTAssertEqual(try firstDigit(.female, 1950), "2") }
    func testGenerateCenturyDigitMale2010() throws { XCTAssertEqual(try firstDigit(.male, 2010), "5") }
    func testGenerateCenturyDigitFemaleResident2010() throws { XCTAssertEqual(try firstDigit(.female, 2010, resident: true), "8") }

    func testGenerateDefunctSectors() throws {
        XCTAssertTrue(Cnp.isValid(try Cnp.generate(options { $0.birthDate = self.d(1979, 8, 3); $0.county = "48" }), at: ref))
        // Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
        var rng = SplitMix64(seed: 3)
        for _ in 0..<200 {
            XCTAssertTrue(Cnp.isValid(try Cnp.generate(options { $0.county = "47" }, using: &rng), at: ref))
        }
        XCTAssertTrue(generateError(options { $0.county = "47"; $0.maxAge = 30 }).contains("Could not generate"))
        XCTAssertTrue(generateError(options { $0.birthDate = self.d(1979, 8, 4); $0.county = "47" }).contains("1979-08-03"))
    }

    func testGenerateRefusesResidentDatesThatCannotRoundTrip() {
        // The second case is a regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
        XCTAssertTrue(generateError(options { $0.resident = true; $0.birthDate = self.d(1920, 1, 1) }).contains("2020-01-01"))
        XCTAssertTrue(generateError(options {
            $0.resident = true
            $0.birthDate = self.d(1920, 1, 1)
            $0.county = "47"
        }).contains("2020-01-01"))
    }

    func testGenerateRejectsUnknownCounty() { _ = generateError(options { $0.county = "99" }) }
    func testGenerateRejectsSequence0() { _ = generateError(options { $0.sequence = 0 }) }
    func testGenerateRejectsSequence1000() { _ = generateError(options { $0.sequence = 1000 }) }
    func testGenerateRejectsMinAgeAboveMaxAge() { _ = generateError(options { $0.minAge = 30; $0.maxAge = 20 }) }
    func testGenerateRejectsBirthDateAfterReferenceDate() { _ = generateError(options { $0.birthDate = self.d(2030, 1, 1) }) }

    func testGenerateRejectsBirthYearBefore1800() {
        _ = generateError(GenerateOptions(birthDate: d(1799, 12, 31), referenceDate: d(1850, 1, 1)))
    }

    func testGenerateRejectsNegativeMinAge() {
        // The other languages pass an unknown sex here; a Swift enum cannot hold one.
        _ = generateError(options { $0.minAge = -1 })
    }
}
