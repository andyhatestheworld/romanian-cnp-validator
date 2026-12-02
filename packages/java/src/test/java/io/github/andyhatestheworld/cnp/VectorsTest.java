package io.github.andyhatestheworld.cnp;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.stream.Stream;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;

/** Runs the shared test vectors (spec/test-vectors.json, generated into TestVectors.java). */
class VectorsTest {

    static Stream<TestVectors.Valid> valid() {
        return TestVectors.VALID.stream();
    }

    static Stream<TestVectors.Invalid> invalid() {
        return TestVectors.INVALID.stream();
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("valid")
    void valid(TestVectors.Valid v) {
        var ref = TestVectors.REFERENCE_DATE;
        assertTrue(Cnp.validate(v.cnp(), ref).valid(), v.description());
        assertTrue(Cnp.isValid(v.cnp(), ref));
        var info = Cnp.parse(v.cnp(), ref).orElseThrow();
        assertEquals(v.sex(), info.sex());
        assertEquals(v.birthDate(), info.birthDate());
        assertEquals(v.centuryInferred(), info.centuryInferred());
        assertEquals(v.resident(), info.resident());
        assertEquals(v.countyCode(), info.county().code());
        assertEquals(v.sequence(), info.sequence());
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("invalid")
    void invalid(TestVectors.Invalid v) {
        var ref = TestVectors.REFERENCE_DATE;
        var result = Cnp.validate(v.cnp(), ref);
        assertFalse(result.valid(), v.description());
        assertEquals(v.error(), result.error());
        assertFalse(Cnp.isValid(v.cnp(), ref));
        assertTrue(Cnp.parse(v.cnp(), ref).isEmpty());
    }
}
