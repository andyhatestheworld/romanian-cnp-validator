import Foundation

/// Sex encoded in the first digit (S).
public enum Sex: String, Hashable, CustomStringConvertible {
    case male
    case female

    public var description: String { rawValue }
}

/// What a JJ code refers to.
public enum CountyType: String, Hashable, CustomStringConvertible {
    case county
    case municipality
    case sector
    case national

    public var description: String { rawValue }
}

/// A plain calendar date, free of time zones.
public struct CnpDate: Hashable, Comparable, CustomStringConvertible {
    public let year: Int
    public let month: Int
    public let day: Int

    /// A date, or `nil` if it does not exist (e.g. 29 February 1900).
    public init?(year: Int, month: Int, day: Int) {
        guard isRealDate(year, month, day) else { return nil }
        self.year = year
        self.month = month
        self.day = day
    }

    /// Parses a strict "YYYY-MM-DD" string into a real date.
    public init?(iso text: String) {
        let b = Array(text.utf8)
        guard b.count == 10, b[4] == UInt8(ascii: "-"), b[7] == UInt8(ascii: "-") else { return nil }
        func number(_ range: Range<Int>) -> Int? {
            var value = 0
            for c in b[range] {
                guard c >= UInt8(ascii: "0"), c <= UInt8(ascii: "9") else { return nil }
                value = value * 10 + Int(c - UInt8(ascii: "0"))
            }
            return value
        }
        guard let y = number(0..<4), let m = number(5..<7), let d = number(8..<10) else { return nil }
        self.init(year: y, month: m, day: d)
    }

    init(unchecked year: Int, _ month: Int, _ day: Int) {
        self.year = year
        self.month = month
        self.day = day
    }

    /// Today's date in the local time zone.
    public static func today() -> CnpDate {
        let c = Calendar(identifier: .gregorian).dateComponents([.year, .month, .day], from: Date())
        return CnpDate(unchecked: c.year!, c.month!, c.day!)
    }

    /// The calendar date of a Foundation `Date` in a time zone (default: local).
    public init(_ date: Date, timeZone: TimeZone = .current) {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = timeZone
        let c = calendar.dateComponents([.year, .month, .day], from: date)
        self.init(unchecked: c.year!, c.month!, c.day!)
    }

    public static func < (a: CnpDate, b: CnpDate) -> Bool {
        (a.year, a.month, a.day) < (b.year, b.month, b.day)
    }

    /// "YYYY-MM-DD"
    public var description: String {
        func pad(_ n: Int, _ width: Int) -> String {
            let s = String(n)
            return String(repeating: "0", count: max(0, width - s.count)) + s
        }
        return "\(pad(year, 4))-\(pad(month, 2))-\(pad(day, 2))"
    }

    /// Days since 1970-01-01 (proleptic Gregorian, H. Hinnant's algorithm).
    var days: Int {
        let y = year - (month <= 2 ? 1 : 0)
        let era = (y >= 0 ? y : y - 399) / 400
        let yoe = y - era * 400
        let doy = (153 * (month + (month > 2 ? -3 : 9)) + 2) / 5 + day - 1
        let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy
        return era * 146_097 + doe - 719_468
    }

    init(days z0: Int) {
        let z = z0 + 719_468
        let era = (z >= 0 ? z : z - 146_096) / 146_097
        let doe = z - era * 146_097
        let yoe = (doe - doe / 1_460 + doe / 36_524 - doe / 146_096) / 365
        let doy = doe - (365 * yoe + yoe / 4 - yoe / 100)
        let mp = (5 * doy + 2) / 153
        let d = doy - (153 * mp + 2) / 5 + 1
        let m = mp < 10 ? mp + 3 : mp - 9
        self.init(unchecked: yoe + era * 400 + (m <= 2 ? 1 : 0), m, d)
    }

    /// The same calendar day `years` earlier; 29 February falls back to 28 February.
    func minusYears(_ years: Int) -> CnpDate {
        let y = year - years
        return CnpDate(unchecked: y, month, min(day, daysInMonth(y, month)))
    }

    /// Full years between `self` (a birth date) and `reference`.
    func age(at reference: CnpDate) -> Int {
        let hadBirthday = (reference.month, reference.day) >= (month, day)
        return reference.year - year - (hadBirthday ? 0 : 1)
    }
}

func isLeapYear(_ y: Int) -> Bool { (y % 4 == 0 && y % 100 != 0) || y % 400 == 0 }

func daysInMonth(_ y: Int, _ m: Int) -> Int {
    switch m {
    case 2: return isLeapYear(y) ? 29 : 28
    case 4, 6, 9, 11: return 30
    default: return 31
    }
}

func isRealDate(_ y: Int, _ m: Int, _ d: Int) -> Bool {
    (1...12).contains(m) && d >= 1 && d <= daysInMonth(y, m)
}

/// One entry of the JJ (county) table.
public struct County: Hashable {
    /// Two-digit code, exactly as it appears in the CNP ("01", "41", "70").
    public let code: String
    /// Romanian name with correct diacritics.
    public let name: String
    /// ISO 3166-2 subdivision code, `nil` for the national code 70.
    public let iso3166_2: String?
    /// What the code refers to.
    public let type: CountyType
    /// Last birth date (inclusive) for which the code can appear, `nil` if open-ended.
    public let validUntil: CnpDate?

    func isValid(for birth: CnpDate) -> Bool {
        validUntil.map { birth <= $0 } ?? true
    }
}

/// Everything a valid CNP encodes.
public struct CnpInfo: Hashable {
    public let cnp: String
    public let sex: Sex
    public let birthDate: CnpDate
    /// Full years at the reference date.
    public let age: Int
    /// True for foreign residents (S = 7/8): the CNP does not encode the century,
    /// so the year is the most recent one that is not in the future.
    public let centuryInferred: Bool
    /// True when S is 7 or 8 (foreign citizen residing in Romania).
    public let resident: Bool
    public let county: County
    /// NNN, 1 to 999.
    public let sequence: Int
    /// C, 0 to 9.
    public let controlDigit: Int
}

/// Why a CNP was rejected. The checks run in this order. `code` is the code
/// shared by every language package, e.g. "INVALID_DATE".
public enum CnpError: String, Error, CustomStringConvertible {
    /// Exists for parity with the other packages; a Swift `String` is always a
    /// string, so this package never returns it.
    case notAString = "NOT_A_STRING"
    case invalidLength = "INVALID_LENGTH"
    case nonDigit = "NON_DIGIT"
    case invalidSexDigit = "INVALID_SEX_DIGIT"
    case nifNotCnp = "NIF_NOT_CNP"
    case invalidDate = "INVALID_DATE"
    case futureDate = "FUTURE_DATE"
    case invalidCounty = "INVALID_COUNTY"
    case countyNotValidForDate = "COUNTY_NOT_VALID_FOR_DATE"
    case invalidSequence = "INVALID_SEQUENCE"
    case invalidControlDigit = "INVALID_CONTROL_DIGIT"

    /// The code shared by every language package.
    public var code: String { rawValue }

    /// Human-readable explanation.
    public var message: String {
        switch self {
        case .notAString: return "A CNP must be passed as a string."
        case .invalidLength: return "A CNP has exactly 13 digits."
        case .nonDigit: return "A CNP contains only the digits 0-9 (no spaces or separators)."
        case .invalidSexDigit: return "The first digit (S) must be between 1 and 8."
        case .nifNotCnp: return "A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP."
        case .invalidDate: return "Digits 2-7 (YYMMDD) are not a real calendar date."
        case .futureDate: return "The birth date is in the future."
        case .invalidCounty: return "Digits 8-9 (JJ) are not a known county code."
        case .countyNotValidForDate: return "This county code was no longer in use on the encoded birth date."
        case .invalidSequence: return "Digits 10-12 (NNN) must be between 001 and 999."
        case .invalidControlDigit: return "The control digit (last digit) does not match."
        }
    }

    public var description: String { "\(code): \(message)" }
}

/// Why `Cnp.generate` could not produce a CNP: the options are invalid or contradictory.
public struct GenerateError: Error, CustomStringConvertible, Equatable {
    public let message: String
    public var description: String { message }
}
