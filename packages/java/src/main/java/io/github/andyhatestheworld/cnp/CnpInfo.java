package io.github.andyhatestheworld.cnp;

import java.time.LocalDate;

/**
 * Everything a valid CNP encodes.
 *
 * @param cnp             the CNP itself
 * @param sex             sex encoded in the first digit
 * @param birthDate       the birth date
 * @param age             full years at the reference date
 * @param centuryInferred true for foreign residents (S = 7/8): the CNP does not encode the
 *                        century, so the year is the most recent one that is not in the future
 * @param resident        true when S is 7 or 8 (foreign citizen residing in Romania)
 * @param county          the JJ entry
 * @param sequence        NNN, 1 to 999
 * @param controlDigit    C, 0 to 9
 */
public record CnpInfo(
        String cnp,
        Sex sex,
        LocalDate birthDate,
        int age,
        boolean centuryInferred,
        boolean resident,
        County county,
        int sequence,
        int controlDigit) {
}
