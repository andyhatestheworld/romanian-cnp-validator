// Mirrors packages/python/tests/test_api.py, packages/javascript/test/api.test.ts,
// packages/php/tests/ApiTest.php, packages/c/tests/test_cpp.cpp and
// packages/csharp/tests/RomanianCnpValidator.Tests/ApiTest.cs one-to-one: keep the files in sync.
package io.github.andyhatestheworld.cnp;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.LocalDate;
import java.util.List;
import java.util.Random;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

class ApiTest {

    private static final LocalDate REF = LocalDate.of(2026, 12, 1);

    private static GenerateOptions.Builder options() {
        return GenerateOptions.builder().referenceDate(REF);
    }

    // ---- computeControlDigit -------------------------------------------------------------

    @Test
    void controlDigitAppliesTheWeights() {
        // 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
        assertEquals("279146358279", Cnp.CONTROL_KEY);
        assertEquals(3, Cnp.computeControlDigit("190010112001"));
    }

    @Test
    void controlDigitRemainder10Becomes1() {
        assertEquals(1, Cnp.computeControlDigit("190010112003"));
    }

    @ParameterizedTest
    @ValueSource(strings = {"19001011200", "1900101120011", "19001011200A"})
    @NullSource
    void controlDigitRejectsAnythingBut12Digits(String bad) {
        assertThrows(IllegalArgumentException.class, () -> Cnp.computeControlDigit(bad));
    }

    // ---- validate / isValid ------------------------------------------------------------------

    @ParameterizedTest
    @ValueSource(strings = {"validate", "isValid", "parse"})
    void rejectsNull(String method) {
        switch (method) {
            case "validate" -> assertEquals(CnpError.NOT_A_STRING, Cnp.validate(null).error());
            case "isValid" -> assertFalse(Cnp.isValid(null));
            default -> assertTrue(Cnp.parse(null).isEmpty());
        }
    }

    @Test
    void resultHasValidFlagErrorAndMessage() {
        assertTrue(Cnp.validate("1900101120013", REF).valid());
        var result = Cnp.validate("1900101120014", REF);
        assertFalse(result.valid());
        assertTrue(result.message().contains("control digit"));
        assertEquals("INVALID_CONTROL_DIGIT", result.error().name());
    }

    @Test
    void referenceDateAcceptsLocalDate() {
        assertTrue(Cnp.isValid("5000229400502", LocalDate.parse("2026-12-01")));
    }

    // The other languages also accept a "YYYY-MM-DD" string and reject malformed ones. A
    // LocalDate cannot be malformed, so these four check the reference-date boundaries instead.
    static Stream<Arguments> referenceDateBoundaries() {
        return Stream.of(
                Arguments.of("born on the reference date is valid", "6261201120011", null),
                Arguments.of("born the day after is in the future", "5261202120014", CnpError.FUTURE_DATE),
                Arguments.of("resident born on the reference date: this century", "8261201400014", null),
                Arguments.of("resident born the day after: previous century", "8261202400017", null));
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("referenceDateBoundaries")
    void referenceDateBoundaries(String label, String cnp, CnpError expected) {
        var result = Cnp.validate(cnp, REF);
        assertEquals(expected, result.error(), label);
        if (expected == null) {
            var info = Cnp.parse(cnp, REF).orElseThrow();
            assertEquals(label.contains("previous century") ? 1926 : 2026, info.birthDate().getYear());
        }
    }

    @Test
    void defaultReferenceDateIsToday() {
        assertTrue(Cnp.isValid(Cnp.generate()));
    }

    // ---- parse -----------------------------------------------------------------------------------

    @Test
    void parseReturnsEveryComponent() {
        var info = Cnp.parse("2851231431232", REF).orElseThrow();
        assertEquals("2851231431232", info.cnp());
        assertEquals(Sex.FEMALE, info.sex());
        assertEquals(LocalDate.of(1985, 12, 31), info.birthDate());
        assertEquals(40, info.age());
        assertFalse(info.centuryInferred());
        assertFalse(info.resident());
        assertEquals(Cnp.getCounty("43").orElseThrow(), info.county());
        assertEquals("București, Sectorul 3", info.county().name());
        assertEquals(123, info.sequence());
        assertEquals(2, info.controlDigit());
    }

    @Test
    void ageAroundTheBirthday() {
        assertEquals(36, Cnp.parse("1900101120013", LocalDate.of(2026, 12, 31)).orElseThrow().age());
        assertEquals(37, Cnp.parse("1900101120013", LocalDate.of(2027, 1, 1)).orElseThrow().age());
    }

    @Test
    void nationalCode70() {
        var county = Cnp.parse("6240615700018", REF).orElseThrow().county();
        assertEquals("70", county.code());
        assertEquals(CountyType.NATIONAL, county.type());
        assertNull(county.iso3166_2());
        assertTrue(county.iso().isEmpty());
    }

    @Test
    void parseResultIsImmutable() {
        // Records have no setters: two parses of the same CNP are equal values.
        var a = Cnp.parse("1900101120013", REF).orElseThrow();
        var b = Cnp.parse("1900101120013", REF).orElseThrow();
        assertEquals(a, b);
        assertEquals(a.hashCode(), b.hashCode());
    }

    // ---- counties ----------------------------------------------------------------------------------

    @Test
    void countyTable() {
        assertEquals(51, Cnp.counties().size());
        assertEquals(41, Cnp.counties().stream().filter(c -> c.type() == CountyType.COUNTY).count());
        assertEquals(LocalDate.of(1979, 8, 3), Cnp.getCounty("47").orElseThrow().validUntil());
        assertTrue(Cnp.getCounty("99").isEmpty());
    }

    @Test
    void countyTableCannotBeModified() {
        List<County> all = Cnp.counties();
        assertThrows(UnsupportedOperationException.class, () -> all.set(0, all.get(1)));
    }

    // ---- generate -----------------------------------------------------------------------------------

    @Test
    void generateProperty() {
        var random = new Random(42);
        for (int i = 0; i < 5000; i++) {
            boolean resident = i % 4 == 0;
            Sex sex = i % 2 == 0 ? Sex.MALE : Sex.FEMALE;
            String cnp = Cnp.generate(options().sex(sex).resident(resident).maxAge(resident ? 99 : 120).random(random).build());
            var info = Cnp.parse(cnp, REF).orElseThrow(() -> new AssertionError(cnp));
            assertEquals(sex, info.sex());
            assertEquals(resident, info.resident());
            assertNotEquals("70", info.county().code());
        }
    }

    @Test
    void generateIsReproducibleWithASeed() {
        var a = options().random(new Random(7)).build();
        var b = options().random(new Random(7)).build();
        assertEquals(List.of(Cnp.generate(a), Cnp.generate(a), Cnp.generate(a)),
                List.of(Cnp.generate(b), Cnp.generate(b), Cnp.generate(b)));
    }

    @Test
    void generateExactOptions() {
        String cnp = Cnp.generate(options().sex(Sex.FEMALE).birthDate(LocalDate.of(2000, 2, 29)).county("12").sequence(7).build());
        assertEquals("600022912007", cnp.substring(0, 12));
        assertEquals(LocalDate.of(2000, 2, 29), Cnp.parse(cnp, REF).orElseThrow().birthDate());
    }

    @Test
    void generateAgeRange() {
        var o = options().minAge(18).maxAge(25).random(new Random(7)).build();
        for (int i = 0; i < 1000; i++) {
            int age = Cnp.parse(Cnp.generate(o), REF).orElseThrow().age();
            assertTrue(age >= 18 && age <= 25, "age " + age);
        }
    }

    static Stream<Arguments> centuryCases() {
        return Stream.of(
                Arguments.of(Sex.MALE, 1850, false, '3'),
                Arguments.of(Sex.FEMALE, 1950, false, '2'),
                Arguments.of(Sex.MALE, 2010, false, '5'),
                Arguments.of(Sex.FEMALE, 2010, true, '8'));
    }

    @ParameterizedTest
    @MethodSource("centuryCases")
    void generateCenturyDigit(Sex sex, int year, boolean resident, char firstDigit) {
        String cnp = Cnp.generate(options().sex(sex).birthDate(LocalDate.of(year, 6, 1)).resident(resident).build());
        assertEquals(firstDigit, cnp.charAt(0));
    }

    @Test
    void generateDefunctSectors() {
        assertTrue(Cnp.isValid(Cnp.generate(options().birthDate(LocalDate.of(1979, 8, 3)).county("48").build()), REF));
        // Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
        var random = new Random(3);
        for (int i = 0; i < 200; i++) {
            assertTrue(Cnp.isValid(Cnp.generate(options().county("47").random(random).build()), REF));
        }
        var impossible = assertThrows(IllegalArgumentException.class,
                () -> Cnp.generate(options().county("47").maxAge(30).build()));
        assertTrue(impossible.getMessage().contains("Could not generate"));
        var tooLate = assertThrows(IllegalArgumentException.class,
                () -> Cnp.generate(options().birthDate(LocalDate.of(1979, 8, 4)).county("47").build()));
        assertTrue(tooLate.getMessage().contains("1979-08-03"));
    }

    @Test
    void generateRefusesResidentDatesThatCannotRoundTrip() {
        // The second case is a regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
        for (String county : new String[] {null, "47"}) {
            var e = assertThrows(IllegalArgumentException.class, () -> Cnp.generate(
                    options().resident(true).birthDate(LocalDate.of(1920, 1, 1)).county(county).build()));
            assertTrue(e.getMessage().contains("2020-01-01"), e.getMessage());
        }
    }

    static Stream<Arguments> badOptions() {
        return Stream.of(
                Arguments.of("unknown county", GenerateOptions.builder().county("99").build()),
                Arguments.of("sequence 0", GenerateOptions.builder().sequence(0).build()),
                Arguments.of("sequence 1000", GenerateOptions.builder().sequence(1000).build()),
                Arguments.of("min age above max age", GenerateOptions.builder().minAge(30).maxAge(20).build()),
                Arguments.of("birth date after reference date",
                        GenerateOptions.builder().birthDate(LocalDate.of(2030, 1, 1)).referenceDate(REF).build()),
                Arguments.of("birth year before 1800", GenerateOptions.builder()
                        .birthDate(LocalDate.of(1799, 12, 31)).referenceDate(LocalDate.of(1850, 1, 1)).build()),
                Arguments.of("negative min age", GenerateOptions.builder().minAge(-1).build()));
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("badOptions")
    void generateRejectsBadOptions(String label, GenerateOptions o) {
        assertThrows(IllegalArgumentException.class, () -> Cnp.generate(o), label);
    }
}
