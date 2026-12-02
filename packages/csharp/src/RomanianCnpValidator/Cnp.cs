using System;
using System.Collections.Generic;
using System.Linq;

namespace RomanianCnpValidator
{
    /// <summary>
    /// Validate, parse and generate Romanian personal numeric codes (CNP).
    /// </summary>
    /// <remarks>
    /// Every method takes an optional <c>referenceDate</c>: the "today" used to reject future
    /// birth dates, compute ages and infer the century of foreign residents. Only its date part
    /// is used. It defaults to today (local time).
    /// </remarks>
    public static class Cnp
    {
        /// <summary>The "magic number": weights applied to the first 12 digits.</summary>
        public const string ControlKey = "279146358279";

        private const int MaxAttempts = 1000;
        private static readonly DateTime MinBirth = new DateTime(1800, 1, 1);
        private static readonly Random SharedRandom = new Random();
        private static readonly object SharedRandomLock = new object();

        private static readonly Dictionary<string, County> CountyByCode =
            CountyTable.All.ToDictionary(c => c.Code, StringComparer.Ordinal);

        /// <summary>The full JJ table.</summary>
        public static IReadOnlyList<County> Counties => CountyTable.All;

        /// <summary>Looks up a JJ code ("01" to "52", "70"). Returns null for unknown codes.</summary>
        public static County? GetCounty(string code) =>
            code != null && CountyByCode.TryGetValue(code, out var county) ? county : null;

        /// <summary>Full validation with a machine-readable reason on failure.</summary>
        public static ValidationResult Validate(string? cnp, DateTime? referenceDate = null)
        {
            var result = Analyze(cnp, referenceDate, out var error);
            return result != null ? new ValidationResult(true) : new ValidationResult(false, error, error.Message());
        }

        /// <summary>True when <paramref name="cnp"/> is a valid Romanian CNP.</summary>
        public static bool IsValid(string? cnp, DateTime? referenceDate = null) => Analyze(cnp, referenceDate, out _) != null;

        /// <summary>Everything a valid CNP encodes, or null (use <see cref="Validate"/> to learn why).</summary>
        public static CnpInfo? Parse(string? cnp, DateTime? referenceDate = null) => Analyze(cnp, referenceDate, out _);

        /// <summary>The .NET-style variant of <see cref="Parse"/>.</summary>
        public static bool TryParse(string? cnp, out CnpInfo? info, DateTime? referenceDate = null)
        {
            info = Analyze(cnp, referenceDate, out _);
            return info != null;
        }

        /// <summary>
        /// Control digit (C) for the first 12 digits: multiply each digit by its weight in 279146358279,
        /// add everything up, take the remainder of the division by 11; a remainder of 10 becomes 1.
        /// </summary>
        /// <exception cref="ArgumentException">Unless <paramref name="first12"/> is exactly 12 digits.</exception>
        public static int ComputeControlDigit(string first12)
        {
            if (first12 == null || first12.Length != 12 || !AllDigits(first12))
            {
                throw new ArgumentException("ComputeControlDigit expects exactly 12 digits", nameof(first12));
            }
            var sum = 0;
            for (var i = 0; i < 12; i++)
            {
                sum += (first12[i] - '0') * (ControlKey[i] - '0');
            }
            var remainder = sum % 11;
            return remainder == 10 ? 1 : remainder;
        }

        /// <summary>
        /// Builds a valid CNP from preferences. Every option you leave unset is random.
        /// Generated numbers are structurally valid and may belong to a real person:
        /// use them for tests and mock data only.
        /// </summary>
        /// <exception cref="ArgumentException">When the options are invalid or contradictory.</exception>
        public static string Generate(GenerateOptions? options = null)
        {
            options ??= new GenerateOptions();
            var random = options.Random;
            var reference = (options.ReferenceDate ?? DateTime.Today).Date;

            int Next(int minInclusive, int maxExclusive)
            {
                if (random != null) return random.Next(minInclusive, maxExclusive);
                lock (SharedRandomLock) return SharedRandom.Next(minInclusive, maxExclusive);
            }

            var sex = options.Sex ?? (Next(0, 2) == 0 ? Sex.Male : Sex.Female);
            if (sex != Sex.Male && sex != Sex.Female)
            {
                throw new ArgumentException($"Sex must be Male or Female, got {(int)sex}", nameof(options));
            }
            CheckRange(options.MinAge, 0, 300, nameof(options.MinAge));
            CheckRange(options.MaxAge, options.MinAge, 300, nameof(options.MaxAge));
            if (options.Sequence.HasValue) CheckRange(options.Sequence.Value, 1, 999, nameof(options.Sequence));

            County? fixedCounty = null;
            if (options.County != null)
            {
                fixedCounty = GetCounty(options.County)
                    ?? throw new ArgumentException($"Unknown county code \"{options.County}\"", nameof(options));
            }

            var fixedDate = options.BirthDate?.Date;
            if (fixedDate > reference) throw new ArgumentException("BirthDate is after ReferenceDate", nameof(options));

            // Some combinations only fit some dates (foreign residents carry no century,
            // sectors 47/48 stopped in 1979): random dates are simply drawn again.
            for (var attempt = 0; attempt < MaxAttempts; attempt++)
            {
                var birth = fixedDate ?? RandomBirthDate(reference, options.MinAge, options.MaxAge, Next);
                var s = SexDigit(sex, birth.Year, options.Resident);

                if (options.Resident)
                {
                    var inferredYear = InferResidentYear(birth.Year % 100, birth.Month, birth.Day, reference);
                    if (inferredYear != birth.Year)
                    {
                        if (fixedDate == null) continue;
                        throw new ArgumentException(
                            "Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates from the last 100 years " +
                            $"can be represented: {Iso(birth)} would read back as {inferredYear:D4}-{birth.Month:D2}-{birth.Day:D2}.",
                            nameof(options));
                    }
                }

                County jj;
                if (fixedCounty != null)
                {
                    jj = fixedCounty;
                }
                else
                {
                    var eligible = CountyTable.All.Where(c => c.Code != "70" && IsValidFor(c, birth)).ToList();
                    jj = eligible[Next(0, eligible.Count)];
                }
                if (!IsValidFor(jj, birth))
                {
                    if (fixedDate == null) continue; // random date too recent for this county: draw another one
                    throw new ArgumentException(
                        $"County code {jj.Code} ({jj.Name}) is only valid for births up to {Iso(jj.ValidUntil!.Value)}",
                        nameof(options));
                }

                var nnn = options.Sequence ?? Next(1, 1000);
                var first12 = $"{s}{birth.Year % 100:D2}{birth.Month:D2}{birth.Day:D2}{jj.Code}{nnn:D3}";
                var cnp = first12 + ComputeControlDigit(first12);

                // Safety net: never hand out a number that our own validator rejects.
                if (Parse(cnp, reference)?.BirthDate != birth)
                {
                    throw new InvalidOperationException($"Internal error: generated an invalid CNP ({cnp}). Please report this.");
                }
                return cnp;
            }
            throw new ArgumentException(
                "Could not generate a CNP that fits the requested age range, county and resident status", nameof(options));
        }

        // ---- internals ------------------------------------------------------------------

        private static CnpInfo? Analyze(string? cnp, DateTime? referenceDate, out CnpError error)
        {
            error = default;
            CnpInfo? Fail(CnpError e, out CnpError slot)
            {
                slot = e;
                return null;
            }

            if (cnp == null) return Fail(CnpError.NotAString, out error);
            if (cnp.Length != 13) return Fail(CnpError.InvalidLength, out error);
            if (!AllDigits(cnp)) return Fail(CnpError.NonDigit, out error);

            var reference = (referenceDate ?? DateTime.Today).Date;
            var s = cnp[0];
            if (s == '9') return Fail(CnpError.NifNotCnp, out error);
            if (s == '0') return Fail(CnpError.InvalidSexDigit, out error);

            var resident = s == '7' || s == '8';
            var sex = (s - '0') % 2 == 1 ? Sex.Male : Sex.Female;
            var yy = TwoDigits(cnp, 1);
            var month = TwoDigits(cnp, 3);
            var day = TwoDigits(cnp, 5);
            int year;
            if (resident)
            {
                year = InferResidentYear(yy, month, day, reference);
            }
            else
            {
                year = (s switch { '1' or '2' => 1900, '3' or '4' => 1800, _ => 2000 }) + yy;
            }

            if (!IsRealDate(year, month, day)) return Fail(CnpError.InvalidDate, out error);
            var birth = new DateTime(year, month, day);
            if (birth > reference) return Fail(CnpError.FutureDate, out error);

            var county = GetCounty(cnp.Substring(7, 2));
            if (county == null) return Fail(CnpError.InvalidCounty, out error);
            if (!IsValidFor(county, birth)) return Fail(CnpError.CountyNotValidForDate, out error);

            var sequence = (cnp[9] - '0') * 100 + TwoDigits(cnp, 10);
            if (sequence == 0) return Fail(CnpError.InvalidSequence, out error);

            var controlDigit = cnp[12] - '0';
            if (ComputeControlDigit(cnp.Substring(0, 12)) != controlDigit) return Fail(CnpError.InvalidControlDigit, out error);

            return new CnpInfo(cnp, sex, birth, AgeAt(birth, reference), resident, resident, county, sequence, controlDigit);
        }

        /// <summary>
        /// The full year for foreign residents (S = 7/8), whose CNP carries no century: the most recent
        /// year ending in <paramref name="yy"/> that does not put the birth date after <paramref name="reference"/>.
        /// </summary>
        private static int InferResidentYear(int yy, int month, int day, DateTime reference)
        {
            var @base = reference.Year - reference.Year % 100;
            foreach (var year in new[] { @base + yy, @base - 100 + yy })
            {
                if (IsRealDate(year, month, day) && new DateTime(year, month, day) <= reference) return year;
            }
            // Not a real date in either century (e.g. 31 February): the date check reports it.
            return @base - 100 + yy;
        }

        private static int SexDigit(Sex sex, int year, bool resident)
        {
            var offset = sex == Sex.Male ? 1 : 2;
            if (resident) return 6 + offset;
            if (year >= 1800 && year <= 1899) return 2 + offset;
            if (year >= 1900 && year <= 1999) return offset;
            if (year >= 2000 && year <= 2099) return 4 + offset;
            throw new ArgumentException($"A CNP can only encode birth years 1800-2099, got {year}");
        }

        private static DateTime RandomBirthDate(DateTime reference, int minAge, int maxAge, Func<int, int, int> next)
        {
            var latest = MinusYears(reference, minAge);
            var earliest = MinusYears(reference, maxAge + 1).AddDays(1);
            if (earliest < MinBirth) earliest = MinBirth;
            if (earliest > latest)
            {
                throw new ArgumentException("No birth date in 1800-01-01 or later fits the requested age range");
            }
            return earliest.AddDays(next(0, (int)(latest - earliest).TotalDays + 1));
        }

        /// <summary>The same calendar day <paramref name="years"/> earlier; 29 February falls back to 28 February.</summary>
        private static DateTime MinusYears(DateTime date, int years)
        {
            var year = date.Year - years;
            if (year < 1) return DateTime.MinValue;
            return new DateTime(year, date.Month, Math.Min(date.Day, DateTime.DaysInMonth(year, date.Month)));
        }

        private static bool IsValidFor(County county, DateTime birth) => county.ValidUntil == null || birth <= county.ValidUntil;

        private static int AgeAt(DateTime birth, DateTime reference)
        {
            var hadBirthday = reference.Month * 100 + reference.Day >= birth.Month * 100 + birth.Day;
            return reference.Year - birth.Year - (hadBirthday ? 0 : 1);
        }

        private static bool IsRealDate(int year, int month, int day) =>
            year >= 1 && year <= 9999 && month >= 1 && month <= 12 && day >= 1 && day <= DateTime.DaysInMonth(year, month);

        private static bool AllDigits(string s)
        {
            foreach (var ch in s)
            {
                if (ch < '0' || ch > '9') return false;
            }
            return true;
        }

        private static int TwoDigits(string s, int index) => (s[index] - '0') * 10 + (s[index + 1] - '0');

        private static string Iso(DateTime d) => $"{d.Year:D4}-{d.Month:D2}-{d.Day:D2}";

        private static void CheckRange(int value, int min, int max, string name)
        {
            if (value < min || value > max)
            {
                throw new ArgumentException($"{name} must be an integer between {min} and {max}, got {value}", name);
            }
        }
    }
}
