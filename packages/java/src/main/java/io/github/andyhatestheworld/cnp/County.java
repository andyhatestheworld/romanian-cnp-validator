package io.github.andyhatestheworld.cnp;

import java.time.LocalDate;
import java.util.Optional;

/**
 * One entry of the JJ (county) table.
 *
 * @param code       two-digit code, exactly as it appears in the CNP (e.g. "01", "41", "70")
 * @param name       Romanian name with correct diacritics
 * @param iso3166_2  ISO 3166-2 subdivision code, or {@code null} for the national code 70
 * @param type       what the code refers to
 * @param validUntil last birth date (inclusive) for which the code can appear, or {@code null} if open-ended
 */
public record County(String code, String name, String iso3166_2, CountyType type, LocalDate validUntil) {

    /** The ISO 3166-2 code, empty for the national code 70. */
    public Optional<String> iso() {
        return Optional.ofNullable(iso3166_2);
    }

    /** The last birth date for which the code can appear, empty if open-ended. */
    public Optional<LocalDate> lastBirthDate() {
        return Optional.ofNullable(validUntil);
    }
}
