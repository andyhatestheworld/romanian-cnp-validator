package io.github.andyhatestheworld.cnp;

/**
 * Outcome of {@link Cnp#validate(String)}.
 *
 * @param valid   true when the CNP is valid
 * @param error   why it was rejected, or {@code null} when valid
 * @param message human-readable explanation, or {@code null} when valid
 */
public record ValidationResult(boolean valid, CnpError error, String message) {

    static final ValidationResult VALID = new ValidationResult(true, null, null);

    static ValidationResult invalid(CnpError error) {
        return new ValidationResult(false, error, error.message());
    }
}
