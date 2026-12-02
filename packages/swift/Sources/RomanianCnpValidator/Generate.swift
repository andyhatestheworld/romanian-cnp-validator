/// Preferences for `Cnp.generate`. Everything you leave `nil` is random.
public struct GenerateOptions {
    public var sex: Sex?
    /// Exact birth date. Overrides `minAge` / `maxAge`.
    public var birthDate: CnpDate?
    /// Minimum age in full years at the reference date.
    public var minAge: Int
    /// Maximum age in full years at the reference date.
    public var maxAge: Int
    /// Two-digit JJ code, e.g. "12" for Cluj. Default: a random code valid for the birth date (never "70").
    public var county: String?
    /// Generate a foreign-resident CNP (S = 7/8).
    public var resident: Bool
    /// NNN, 1 to 999.
    public var sequence: Int?
    /// The "today" used for ages. Default: today.
    public var referenceDate: CnpDate?
    /// Seed for reproducible mock data. Default: a random seed.
    public var seed: UInt64?

    public init(
        sex: Sex? = nil,
        birthDate: CnpDate? = nil,
        minAge: Int = 0,
        maxAge: Int = 100,
        county: String? = nil,
        resident: Bool = false,
        sequence: Int? = nil,
        referenceDate: CnpDate? = nil,
        seed: UInt64? = nil
    ) {
        self.sex = sex
        self.birthDate = birthDate
        self.minAge = minAge
        self.maxAge = maxAge
        self.county = county
        self.resident = resident
        self.sequence = sequence
        self.referenceDate = referenceDate
        self.seed = seed
    }
}

/// SplitMix64: small, seedable and the same on every platform (Swift's own
/// generator cannot be seeded).
public struct SplitMix64: RandomNumberGenerator {
    private var state: UInt64

    public init(seed: UInt64) { state = seed }

    public mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }
}

extension Cnp {
    private static let maxAttempts = 1000
    private static let minBirth = CnpDate(unchecked: 1800, 1, 1)

    /// Builds a valid CNP from preferences. Throws a `GenerateError` when the options
    /// are invalid or contradictory.
    ///
    /// Generated numbers are structurally valid and may belong to a real person:
    /// use them for tests and mock data only.
    public static func generate(_ options: GenerateOptions = GenerateOptions()) throws -> String {
        var rng = SplitMix64(seed: options.seed ?? UInt64.random(in: 0...UInt64.max))
        return try generate(options, using: &rng)
    }

    /// Like `generate(_:)`, drawing from your own generator, so several calls can
    /// share one reproducible stream.
    public static func generate<R: RandomNumberGenerator>(_ options: GenerateOptions, using rng: inout R) throws -> String {
        func fail(_ message: String) -> GenerateError { GenerateError(message: message) }
        let reference = options.referenceDate ?? .today()
        let sex = options.sex ?? (Int.random(in: 0...1, using: &rng) == 0 ? .male : .female)
        guard (0...300).contains(options.minAge) else {
            throw fail("minAge must be an integer between 0 and 300, got \(options.minAge)")
        }
        guard options.maxAge >= options.minAge, options.maxAge <= 300 else {
            throw fail("maxAge must be an integer between \(options.minAge) and 300, got \(options.maxAge)")
        }
        if let n = options.sequence, !(1...999).contains(n) {
            throw fail("sequence must be an integer between 1 and 999, got \(n)")
        }
        var fixedCounty: County?
        if let code = options.county {
            guard let c = county(code: code) else { throw fail("Unknown county code \"\(code)\"") }
            fixedCounty = c
        }
        if let birth = options.birthDate, birth > reference {
            throw fail("birthDate is after referenceDate")
        }

        // Some combinations only fit some dates (foreign residents carry no century,
        // sectors 47/48 stopped in 1979): random dates are simply drawn again.
        for _ in 0..<maxAttempts {
            let birth = try options.birthDate ?? randomBirthDate(reference, options.minAge, options.maxAge, &rng)
            let offset = sex == .male ? 1 : 2
            let s: Int
            if options.resident {
                s = 6 + offset
            } else {
                switch birth.year {
                case 1800...1899: s = 2 + offset
                case 1900...1999: s = offset
                case 2000...2099: s = 4 + offset
                default: throw fail("A CNP can only encode birth years 1800-2099, got \(birth.year)")
                }
            }

            if options.resident {
                let inferred = inferResidentYear(birth.year % 100, birth.month, birth.day, reference)
                if inferred != birth.year {
                    if options.birthDate == nil { continue }
                    let readBack = CnpDate(unchecked: inferred, birth.month, birth.day)
                    throw fail("Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates from the "
                        + "last 100 years can be represented: \(birth) would read back as \(readBack).")
                }
            }

            let jj: County
            if let c = fixedCounty {
                jj = c
            } else {
                let eligible = counties.filter { $0.code != "70" && $0.isValid(for: birth) }
                jj = eligible[Int.random(in: 0..<eligible.count, using: &rng)]
            }
            if !jj.isValid(for: birth) {
                if options.birthDate == nil { continue } // random date too recent for this county: draw another one
                throw fail("County code \(jj.code) (\(jj.name)) is only valid for births up to \(jj.validUntil!)")
            }

            let nnn = options.sequence ?? Int.random(in: 1...999, using: &rng)
            func pad(_ n: Int, _ width: Int) -> String {
                let s = String(n)
                return String(repeating: "0", count: width - s.count) + s
            }
            let first12 = "\(s)\(pad(birth.year % 100, 2))\(pad(birth.month, 2))\(pad(birth.day, 2))\(jj.code)\(pad(nnn, 3))"
            let cnp = first12 + String(computeControlDigit(first12)!)

            // Safety net: never hand out a number that our own validator rejects.
            guard case .success(let info) = analyze(cnp, reference), info.birthDate == birth else {
                preconditionFailure("internal error: generated an invalid CNP (\(cnp)); please report this")
            }
            return cnp
        }
        throw fail("Could not generate a CNP that fits the requested age range, county and resident status")
    }

    /// A random birth date whose age at `reference` is within [minAge, maxAge].
    private static func randomBirthDate<R: RandomNumberGenerator>(
        _ reference: CnpDate, _ minAge: Int, _ maxAge: Int, _ rng: inout R
    ) throws -> CnpDate {
        let latest = reference.minusYears(minAge).days
        let earliest = max(reference.minusYears(maxAge + 1).days + 1, minBirth.days)
        guard earliest <= latest else {
            throw GenerateError(message: "No birth date in 1800-01-01 or later fits the requested age range")
        }
        return CnpDate(days: Int.random(in: earliest...latest, using: &rng))
    }
}
