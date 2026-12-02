package io.github.andyhatestheworld.cnp;

import java.time.LocalDate;
import java.util.Random;

/**
 * Preferences for {@link Cnp#generate(GenerateOptions)}. Everything you leave unset is random.
 *
 * <pre>{@code
 * Cnp.generate(GenerateOptions.builder().sex(Sex.FEMALE).minAge(18).maxAge(30).build());
 * }</pre>
 *
 * @param sex           random when {@code null}
 * @param birthDate     exact birth date; overrides {@code minAge} / {@code maxAge}
 * @param minAge        minimum age in full years at the reference date (default 0)
 * @param maxAge        maximum age in full years at the reference date (default 100)
 * @param county        two-digit JJ code, e.g. "12" for Cluj; default: a random code valid for the date (never "70")
 * @param resident      generate a foreign-resident CNP (S = 7/8)
 * @param sequence      NNN, 1 to 999; random when {@code null}
 * @param referenceDate the "today" used for ages; today when {@code null}
 * @param random        source of randomness; pass {@code new Random(seed)} for reproducible mock data
 */
public record GenerateOptions(
        Sex sex,
        LocalDate birthDate,
        int minAge,
        int maxAge,
        String county,
        boolean resident,
        Integer sequence,
        LocalDate referenceDate,
        Random random) {

    /** A builder with the defaults: everything random, ages 0 to 100. */
    public static Builder builder() {
        return new Builder();
    }

    /** Mutable builder for {@link GenerateOptions}. */
    public static final class Builder {
        private Sex sex;
        private LocalDate birthDate;
        private int minAge = 0;
        private int maxAge = 100;
        private String county;
        private boolean resident;
        private Integer sequence;
        private LocalDate referenceDate;
        private Random random;

        private Builder() {
        }

        /**
         * @param value the sex, or {@code null} for random
         * @return this builder
         */
        public Builder sex(Sex value) {
            sex = value;
            return this;
        }

        /**
         * @param value an exact birth date
         * @return this builder
         */
        public Builder birthDate(LocalDate value) {
            birthDate = value;
            return this;
        }

        /**
         * @param value minimum age in full years
         * @return this builder
         */
        public Builder minAge(int value) {
            minAge = value;
            return this;
        }

        /**
         * @param value maximum age in full years
         * @return this builder
         */
        public Builder maxAge(int value) {
            maxAge = value;
            return this;
        }

        /**
         * @param value a two-digit JJ code
         * @return this builder
         */
        public Builder county(String value) {
            county = value;
            return this;
        }

        /**
         * @param value true for a foreign-resident CNP
         * @return this builder
         */
        public Builder resident(boolean value) {
            resident = value;
            return this;
        }

        /**
         * @param value NNN, 1 to 999
         * @return this builder
         */
        public Builder sequence(Integer value) {
            sequence = value;
            return this;
        }

        /**
         * @param value the "today" used for ages
         * @return this builder
         */
        public Builder referenceDate(LocalDate value) {
            referenceDate = value;
            return this;
        }

        /**
         * @param value a source of randomness
         * @return this builder
         */
        public Builder random(Random value) {
            random = value;
            return this;
        }

        /**
         * @return the options
         */
        public GenerateOptions build() {
            return new GenerateOptions(sex, birthDate, minAge, maxAge, county, resident, sequence, referenceDate, random);
        }
    }
}
