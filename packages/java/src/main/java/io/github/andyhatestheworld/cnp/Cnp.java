package io.github.andyhatestheworld.cnp;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Random;
import java.util.concurrent.ThreadLocalRandom;
import java.util.function.IntBinaryOperator;

/**
 * Validate, parse and generate Romanian personal numeric codes (CNP).
 *
 * <p>Every method has an overload taking a {@code referenceDate}: the "today" used to reject
 * future birth dates, compute ages and infer the century of foreign residents. Without it,
 * today's date in the system time zone is used.
 *
 * <pre>{@code
 * Cnp.isValid("1900101120013");                        // true
 * Cnp.validate("9900101120011").error();               // CnpError.NIF_NOT_CNP
 * Cnp.parse("1900101120013").orElseThrow().county();   // County[code=12, name=Cluj, ...]
 * }</pre>
 */
public final class Cnp {

    /** The "magic number": weights applied to the first 12 digits. */
    public static final String CONTROL_KEY = "279146358279";

    private static final int MAX_ATTEMPTS = 1000;
    private static final LocalDate MIN_BIRTH = LocalDate.of(1800, 1, 1);
    private static final Map<String, County> COUNTY_BY_CODE = new HashMap<>();

    static {
        for (County c : CountyTable.ALL) {
            COUNTY_BY_CODE.put(c.code(), c);
        }
    }

    private Cnp() {
    }

    // ---- validation ------------------------------------------------------------------

    /**
     * Full validation with a machine-readable reason on failure, against today's date.
     *
     * @param cnp the CNP to check (may be {@code null})
     * @return the result
     */
    public static ValidationResult validate(String cnp) {
        return validate(cnp, null);
    }

    /**
     * Full validation with a machine-readable reason on failure.
     *
     * @param cnp           the CNP to check (may be {@code null})
     * @param referenceDate the "today" to check against; {@code null} means today
     * @return the result
     */
    public static ValidationResult validate(String cnp, LocalDate referenceDate) {
        Analysis a = analyze(cnp, referenceDate);
        return a.info != null ? ValidationResult.VALID : ValidationResult.invalid(a.error);
    }

    /**
     * @param cnp the CNP to check (may be {@code null})
     * @return true when {@code cnp} is a valid Romanian CNP today
     */
    public static boolean isValid(String cnp) {
        return isValid(cnp, null);
    }

    /**
     * @param cnp           the CNP to check (may be {@code null})
     * @param referenceDate the "today" to check against; {@code null} means today
     * @return true when {@code cnp} is a valid Romanian CNP
     */
    public static boolean isValid(String cnp, LocalDate referenceDate) {
        return analyze(cnp, referenceDate).info != null;
    }

    /**
     * @param cnp the CNP to parse (may be {@code null})
     * @return everything it encodes, or empty when it is invalid (use {@link #validate(String)} to learn why)
     */
    public static Optional<CnpInfo> parse(String cnp) {
        return parse(cnp, null);
    }

    /**
     * @param cnp           the CNP to parse (may be {@code null})
     * @param referenceDate the "today" used for the age; {@code null} means today
     * @return everything it encodes, or empty when it is invalid
     */
    public static Optional<CnpInfo> parse(String cnp, LocalDate referenceDate) {
        return Optional.ofNullable(analyze(cnp, referenceDate).info);
    }

    /**
     * Control digit (C) for the first 12 digits: multiply each digit by its weight in
     * 279146358279, add everything up, take the remainder of the division by 11;
     * a remainder of 10 becomes 1.
     *
     * @param first12 exactly 12 digits
     * @return the control digit, 0 to 9
     * @throws IllegalArgumentException unless {@code first12} is exactly 12 digits
     */
    public static int computeControlDigit(String first12) {
        if (first12 == null || first12.length() != 12 || !allDigits(first12)) {
            throw new IllegalArgumentException("computeControlDigit expects exactly 12 digits");
        }
        int sum = 0;
        for (int i = 0; i < 12; i++) {
            sum += (first12.charAt(i) - '0') * (CONTROL_KEY.charAt(i) - '0');
        }
        int remainder = sum % 11;
        return remainder == 10 ? 1 : remainder;
    }

    // ---- counties ---------------------------------------------------------------------

    /**
     * @param code a JJ code ("01" to "52", "70")
     * @return the county, or empty for unknown codes
     */
    public static Optional<County> getCounty(String code) {
        return Optional.ofNullable(code == null ? null : COUNTY_BY_CODE.get(code));
    }

    /** @return the full JJ table (unmodifiable) */
    public static List<County> counties() {
        return CountyTable.ALL;
    }

    // ---- generation ------------------------------------------------------------------------

    /**
     * A fully random, valid CNP.
     *
     * @return the CNP
     */
    public static String generate() {
        return generate(GenerateOptions.builder().build());
    }

    /**
     * Builds a valid CNP from preferences. Everything you leave unset is random.
     *
     * <p>Generated numbers are structurally valid and may belong to a real person:
     * use them for tests and mock data only.
     *
     * @param options the preferences
     * @return the CNP
     * @throws IllegalArgumentException when the options are invalid or contradictory
     */
    public static String generate(GenerateOptions options) {
        Random seeded = options.random();
        IntBinaryOperator next = seeded != null
                ? (min, maxExclusive) -> seeded.nextInt(maxExclusive - min) + min
                : (min, maxExclusive) -> ThreadLocalRandom.current().nextInt(min, maxExclusive);
        LocalDate reference = options.referenceDate() != null ? options.referenceDate() : LocalDate.now();

        Sex sex = options.sex() != null ? options.sex() : (next.applyAsInt(0, 2) == 0 ? Sex.MALE : Sex.FEMALE);
        checkRange(options.minAge(), 0, 300, "minAge");
        checkRange(options.maxAge(), options.minAge(), 300, "maxAge");
        if (options.sequence() != null) {
            checkRange(options.sequence(), 1, 999, "sequence");
        }

        County fixedCounty = null;
        if (options.county() != null) {
            fixedCounty = getCounty(options.county()).orElseThrow(
                    () -> new IllegalArgumentException("Unknown county code \"" + options.county() + "\""));
        }

        LocalDate fixedDate = options.birthDate();
        if (fixedDate != null && fixedDate.isAfter(reference)) {
            throw new IllegalArgumentException("birthDate is after referenceDate");
        }

        // Some combinations only fit some dates (foreign residents carry no century,
        // sectors 47/48 stopped in 1979): random dates are simply drawn again.
        for (int attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
            LocalDate birth = fixedDate != null ? fixedDate
                    : randomBirthDate(reference, options.minAge(), options.maxAge(), next);
            int s = sexDigit(sex, birth.getYear(), options.resident());

            if (options.resident()) {
                int inferredYear = inferResidentYear(birth.getYear() % 100, birth.getMonthValue(), birth.getDayOfMonth(), reference);
                if (inferredYear != birth.getYear()) {
                    if (fixedDate == null) {
                        continue;
                    }
                    throw new IllegalArgumentException(String.format(
                            "Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates from the "
                                    + "last 100 years can be represented: %s would read back as %04d-%02d-%02d.",
                            birth, inferredYear, birth.getMonthValue(), birth.getDayOfMonth()));
                }
            }

            County jj;
            if (fixedCounty != null) {
                jj = fixedCounty;
            } else {
                List<County> eligible = new ArrayList<>();
                for (County c : CountyTable.ALL) {
                    if (!c.code().equals("70") && isValidFor(c, birth)) {
                        eligible.add(c);
                    }
                }
                jj = eligible.get(next.applyAsInt(0, eligible.size()));
            }
            if (!isValidFor(jj, birth)) {
                if (fixedDate == null) {
                    continue; // random date too recent for this county: draw another one
                }
                throw new IllegalArgumentException("County code " + jj.code() + " (" + jj.name()
                        + ") is only valid for births up to " + jj.validUntil());
            }

            int nnn = options.sequence() != null ? options.sequence() : next.applyAsInt(1, 1000);
            String first12 = String.format("%d%02d%02d%02d%s%03d",
                    s, birth.getYear() % 100, birth.getMonthValue(), birth.getDayOfMonth(), jj.code(), nnn);
            String cnp = first12 + computeControlDigit(first12);

            // Safety net: never hand out a number that our own validator rejects.
            Optional<CnpInfo> check = parse(cnp, reference);
            if (check.isEmpty() || !check.get().birthDate().equals(birth)) {
                throw new IllegalStateException("Internal error: generated an invalid CNP (" + cnp + "). Please report this.");
            }
            return cnp;
        }
        throw new IllegalArgumentException(
                "Could not generate a CNP that fits the requested age range, county and resident status");
    }

    // ---- internals ------------------------------------------------------------------------------

    private record Analysis(CnpInfo info, CnpError error) {
        static Analysis fail(CnpError error) {
            return new Analysis(null, error);
        }
    }

    private static Analysis analyze(String cnp, LocalDate referenceDate) {
        if (cnp == null) return Analysis.fail(CnpError.NOT_A_STRING);
        if (cnp.length() != 13) return Analysis.fail(CnpError.INVALID_LENGTH);
        if (!allDigits(cnp)) return Analysis.fail(CnpError.NON_DIGIT);

        LocalDate reference = referenceDate != null ? referenceDate : LocalDate.now();
        char s = cnp.charAt(0);
        if (s == '9') return Analysis.fail(CnpError.NIF_NOT_CNP);
        if (s == '0') return Analysis.fail(CnpError.INVALID_SEX_DIGIT);

        boolean resident = s == '7' || s == '8';
        Sex sex = (s - '0') % 2 == 1 ? Sex.MALE : Sex.FEMALE;
        int yy = twoDigits(cnp, 1);
        int month = twoDigits(cnp, 3);
        int day = twoDigits(cnp, 5);
        int year = resident
                ? inferResidentYear(yy, month, day, reference)
                : switch (s) {
                    case '1', '2' -> 1900;
                    case '3', '4' -> 1800;
                    default -> 2000;
                } + yy;

        if (!isRealDate(year, month, day)) return Analysis.fail(CnpError.INVALID_DATE);
        LocalDate birth = LocalDate.of(year, month, day);
        if (birth.isAfter(reference)) return Analysis.fail(CnpError.FUTURE_DATE);

        County county = COUNTY_BY_CODE.get(cnp.substring(7, 9));
        if (county == null) return Analysis.fail(CnpError.INVALID_COUNTY);
        if (!isValidFor(county, birth)) return Analysis.fail(CnpError.COUNTY_NOT_VALID_FOR_DATE);

        int sequence = Integer.parseInt(cnp.substring(9, 12));
        if (sequence == 0) return Analysis.fail(CnpError.INVALID_SEQUENCE);

        int controlDigit = cnp.charAt(12) - '0';
        if (computeControlDigit(cnp.substring(0, 12)) != controlDigit) return Analysis.fail(CnpError.INVALID_CONTROL_DIGIT);

        return new Analysis(new CnpInfo(cnp, sex, birth, ageAt(birth, reference), resident, resident, county, sequence,
                controlDigit), null);
    }

    /**
     * The full year for foreign residents (S = 7/8), whose CNP carries no century: the most
     * recent year ending in {@code yy} that does not put the birth date after {@code reference}.
     */
    private static int inferResidentYear(int yy, int month, int day, LocalDate reference) {
        int base = reference.getYear() - reference.getYear() % 100;
        for (int year : new int[] {base + yy, base - 100 + yy}) {
            if (isRealDate(year, month, day) && !LocalDate.of(year, month, day).isAfter(reference)) {
                return year;
            }
        }
        // Not a real date in either century (e.g. 31 February): the date check reports it.
        return base - 100 + yy;
    }

    private static int sexDigit(Sex sex, int year, boolean resident) {
        int offset = sex == Sex.MALE ? 1 : 2;
        if (resident) return 6 + offset;
        if (year >= 1800 && year <= 1899) return 2 + offset;
        if (year >= 1900 && year <= 1999) return offset;
        if (year >= 2000 && year <= 2099) return 4 + offset;
        throw new IllegalArgumentException("A CNP can only encode birth years 1800-2099, got " + year);
    }

    private static LocalDate randomBirthDate(LocalDate reference, int minAge, int maxAge, IntBinaryOperator next) {
        LocalDate latest = reference.minusYears(minAge); // 29 February falls back to 28 February
        LocalDate earliest = reference.minusYears(maxAge + 1L).plusDays(1);
        if (earliest.isBefore(MIN_BIRTH)) earliest = MIN_BIRTH;
        if (earliest.isAfter(latest)) {
            throw new IllegalArgumentException("No birth date in 1800-01-01 or later fits the requested age range");
        }
        long days = ChronoUnit.DAYS.between(earliest, latest);
        return earliest.plusDays(next.applyAsInt(0, (int) days + 1));
    }

    private static boolean isValidFor(County county, LocalDate birth) {
        return county.validUntil() == null || !birth.isAfter(county.validUntil());
    }

    private static int ageAt(LocalDate birth, LocalDate reference) {
        boolean hadBirthday = reference.getMonthValue() * 100 + reference.getDayOfMonth()
                >= birth.getMonthValue() * 100 + birth.getDayOfMonth();
        return reference.getYear() - birth.getYear() - (hadBirthday ? 0 : 1);
    }

    private static boolean isRealDate(int year, int month, int day) {
        return month >= 1 && month <= 12 && day >= 1 && day <= java.time.YearMonth.of(year, month).lengthOfMonth();
    }

    private static boolean allDigits(String s) {
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            if (ch < '0' || ch > '9') return false;
        }
        return true;
    }

    private static int twoDigits(String s, int index) {
        return (s.charAt(index) - '0') * 10 + (s.charAt(index + 1) - '0');
    }

    private static void checkRange(int value, int min, int max, String name) {
        if (value < min || value > max) {
            throw new IllegalArgumentException(name + " must be an integer between " + min + " and " + max + ", got " + value);
        }
    }
}
