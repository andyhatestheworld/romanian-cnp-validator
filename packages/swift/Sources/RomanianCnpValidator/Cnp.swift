/// Validate, parse and generate Romanian personal numeric codes (CNP).
///
///     Cnp.isValid("1900101120013")                    // true
///     Cnp.validationError("9900101120011")            // .nifNotCnp
///     try Cnp.parse("1900101120013").county.name      // "Cluj"
///
/// Every function takes an optional `at:` reference date: the "today" used to
/// reject future birth dates, compute ages and infer the century of foreign
/// residents. It defaults to today in the local time zone.
public enum Cnp {
    /// The "magic number": the weights applied to the first 12 digits.
    public static let controlKey = "279146358279"

    /// The full JJ table.
    public static let counties: [County] = countyTable

    private static let countyByCode: [String: County] =
        Dictionary(uniqueKeysWithValues: countyTable.map { ($0.code, $0) })

    /// Looks up a JJ code ("01" to "52", "70").
    public static func county(code: String) -> County? {
        countyByCode[code]
    }

    /// True when `cnp` is a valid Romanian CNP.
    public static func isValid(_ cnp: String, at reference: CnpDate? = nil) -> Bool {
        validationError(cnp, at: reference) == nil
    }

    /// Why `cnp` is invalid, or `nil` when it is valid.
    public static func validationError(_ cnp: String, at reference: CnpDate? = nil) -> CnpError? {
        if case .failure(let error) = analyze(cnp, reference ?? .today()) { return error }
        return nil
    }

    /// Everything a valid CNP encodes. Throws a `CnpError` when it is invalid.
    public static func parse(_ cnp: String, at reference: CnpDate? = nil) throws -> CnpInfo {
        try analyze(cnp, reference ?? .today()).get()
    }

    /// Control digit (C) for the first 12 digits: multiply each digit by its weight
    /// in 279146358279, add everything up, take the remainder of the division by 11;
    /// a remainder of 10 becomes 1. `nil` unless `first12` is exactly 12 digits.
    public static func computeControlDigit(_ first12: String) -> Int? {
        let b = Array(first12.utf8)
        guard b.count == 12, b.allSatisfy(isDigit) else { return nil }
        let key = Array(controlKey.utf8)
        var sum = 0
        for i in 0..<12 {
            sum += Int(b[i] - zero) * Int(key[i] - zero)
        }
        let remainder = sum % 11
        return remainder == 10 ? 1 : remainder
    }

    // ---- internals ----------------------------------------------------------------

    private static let zero = UInt8(ascii: "0")

    private static func isDigit(_ c: UInt8) -> Bool { c >= zero && c <= UInt8(ascii: "9") }

    static func analyze(_ cnp: String, _ reference: CnpDate) -> Result<CnpInfo, CnpError> {
        let b = Array(cnp.utf8)
        // Bytes, not Characters: a multi-byte character can only make a 13-byte
        // string fail the digit check below, never pass it.
        guard b.count == 13 else { return .failure(.invalidLength) }
        guard b.allSatisfy(isDigit) else { return .failure(.nonDigit) }
        func digit(_ i: Int) -> Int { Int(b[i] - zero) }
        func two(_ i: Int) -> Int { digit(i) * 10 + digit(i + 1) }

        let s = digit(0)
        if s == 9 { return .failure(.nifNotCnp) }
        if s == 0 { return .failure(.invalidSexDigit) }

        let resident = s == 7 || s == 8
        let sex: Sex = s % 2 == 1 ? .male : .female
        let (yy, month, day) = (two(1), two(3), two(5))
        let year: Int
        switch s {
        case 7, 8: year = inferResidentYear(yy, month, day, reference)
        case 1, 2: year = 1900 + yy
        case 3, 4: year = 1800 + yy
        default: year = 2000 + yy
        }

        guard isRealDate(year, month, day) else { return .failure(.invalidDate) }
        let birth = CnpDate(unchecked: year, month, day)
        guard birth <= reference else { return .failure(.futureDate) }

        guard let county = countyByCode[String(decoding: b[7..<9], as: UTF8.self)] else {
            return .failure(.invalidCounty)
        }
        guard county.isValid(for: birth) else { return .failure(.countyNotValidForDate) }

        let sequence = digit(9) * 100 + two(10)
        guard sequence != 0 else { return .failure(.invalidSequence) }

        let control = digit(12)
        guard computeControlDigit(String(decoding: b[0..<12], as: UTF8.self)) == control else {
            return .failure(.invalidControlDigit)
        }

        return .success(CnpInfo(
            cnp: cnp,
            sex: sex,
            birthDate: birth,
            age: birth.age(at: reference),
            centuryInferred: resident,
            resident: resident,
            county: county,
            sequence: sequence,
            controlDigit: control
        ))
    }

    /// The full year for foreign residents (S = 7/8), whose CNP carries no century:
    /// the most recent year ending in `yy` that does not put the birth date after
    /// `reference`.
    static func inferResidentYear(_ yy: Int, _ month: Int, _ day: Int, _ reference: CnpDate) -> Int {
        let base = reference.year - reference.year % 100
        for year in [base + yy, base - 100 + yy] where isRealDate(year, month, day) {
            if CnpDate(unchecked: year, month, day) <= reference { return year }
        }
        // Not a real date in either century (e.g. 31 February): the date check reports it.
        return base - 100 + yy
    }
}
