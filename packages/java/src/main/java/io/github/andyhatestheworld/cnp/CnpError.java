package io.github.andyhatestheworld.cnp;

/**
 * Reason a CNP was rejected. The checks run in this order. Each constant's
 * {@link #name()} is the code shared by every language package, e.g. {@code "INVALID_DATE"}.
 */
public enum CnpError {
    NOT_A_STRING("A CNP must be passed as a string."),
    INVALID_LENGTH("A CNP has exactly 13 digits."),
    NON_DIGIT("A CNP contains only the digits 0-9 (no spaces or separators)."),
    INVALID_SEX_DIGIT("The first digit (S) must be between 1 and 8."),
    NIF_NOT_CNP("A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP."),
    INVALID_DATE("Digits 2-7 (YYMMDD) are not a real calendar date."),
    FUTURE_DATE("The birth date is in the future."),
    INVALID_COUNTY("Digits 8-9 (JJ) are not a known county code."),
    COUNTY_NOT_VALID_FOR_DATE("This county code was no longer in use on the encoded birth date."),
    INVALID_SEQUENCE("Digits 10-12 (NNN) must be between 001 and 999."),
    INVALID_CONTROL_DIGIT("The control digit (last digit) does not match.");

    private final String message;

    CnpError(String message) {
        this.message = message;
    }

    /** Human-readable explanation. */
    public String message() {
        return message;
    }
}
