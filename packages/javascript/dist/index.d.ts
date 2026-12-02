/** Sex encoded in the first digit (S). */
type Sex = 'male' | 'female';
/** What a JJ code refers to. */
type CountyType = 'county' | 'municipality' | 'sector' | 'national';
/** One entry of the JJ (county) table. */
interface County {
    /** Two-digit code, exactly as it appears in the CNP (e.g. "01", "41", "70"). */
    readonly code: string;
    /** Romanian name with correct diacritics. */
    readonly name: string;
    /** ISO 3166-2 subdivision code, or null for the national code 70. */
    readonly iso3166_2: string | null;
    readonly type: CountyType;
    /** Last birth date (inclusive, YYYY-MM-DD) for which the code can appear, or null if open-ended. */
    readonly validUntil: string | null;
}
/** Machine-readable reason a CNP was rejected. The checks run in this order. */
type CnpErrorCode = 'NOT_A_STRING' | 'INVALID_LENGTH' | 'NON_DIGIT' | 'INVALID_SEX_DIGIT' | 'NIF_NOT_CNP' | 'INVALID_DATE' | 'FUTURE_DATE' | 'INVALID_COUNTY' | 'COUNTY_NOT_VALID_FOR_DATE' | 'INVALID_SEQUENCE' | 'INVALID_CONTROL_DIGIT';
/** A calendar date: a `Date` (its local year/month/day are used) or a `YYYY-MM-DD` string. */
type DateInput = Date | string;
interface ValidateOptions {
    /**
     * The "today" used to reject future birth dates, compute ages and infer the
     * century of foreign residents (S = 7/8). Defaults to the current date.
     */
    referenceDate?: DateInput;
}
type ValidationResult = {
    readonly valid: true;
} | {
    readonly valid: false;
    readonly error: CnpErrorCode;
    readonly message: string;
};
interface CnpInfo {
    readonly cnp: string;
    readonly sex: Sex;
    /** ISO date, YYYY-MM-DD. */
    readonly birthDate: string;
    readonly year: number;
    readonly month: number;
    readonly day: number;
    /** Full years at `referenceDate`. */
    readonly age: number;
    /**
     * True for foreign residents (S = 7/8): the CNP does not encode the century,
     * so the year is the most recent one that is not in the future.
     */
    readonly centuryInferred: boolean;
    /** True when S is 7 or 8 (foreign citizen residing in Romania). */
    readonly resident: boolean;
    readonly county: County;
    /** NNN, 1 to 999. */
    readonly sequence: number;
    /** C, 0 to 9. */
    readonly controlDigit: number;
}
interface GenerateOptions {
    sex?: Sex;
    /** Exact birth date. Overrides `minAge` / `maxAge`. */
    birthDate?: DateInput;
    /** Minimum age in full years at `referenceDate`. Default 0. */
    minAge?: number;
    /** Maximum age in full years at `referenceDate`. Default 100. */
    maxAge?: number;
    /** Two-digit JJ code, e.g. "12" for Cluj. Default: a random code valid for the birth date (never "70"). */
    county?: string;
    /** Generate a foreign-resident CNP (S = 7/8). Default false. */
    resident?: boolean;
    /** NNN, 1 to 999. Default random. */
    sequence?: number;
    referenceDate?: DateInput;
    /** Source of randomness in [0, 1). Pass a seeded PRNG for reproducible mock data. Default Math.random. */
    random?: () => number;
}

/** The "magic number": weights applied to the first 12 digits. */
declare const CONTROL_KEY = "279146358279";
/** Looks up a JJ code ("01" to "52", "70"). Returns undefined for unknown codes. */
declare function getCounty(code: string): County | undefined;
/**
 * Computes the control digit (C) for the first 12 digits of a CNP:
 * multiply each digit by its weight in 279146358279, add everything up,
 * take the remainder of the division by 11; a remainder of 10 becomes 1.
 */
declare function computeControlDigit(first12: string): number;
/** Full validation with a machine-readable reason on failure. */
declare function validate(cnp: unknown, options?: ValidateOptions): ValidationResult;
/** True when `cnp` is a valid Romanian CNP. */
declare function isValid(cnp: unknown, options?: ValidateOptions): boolean;
/** Extracts everything a valid CNP encodes. Returns null when the CNP is invalid (use `validate` to learn why). */
declare function parse(cnp: unknown, options?: ValidateOptions): CnpInfo | null;

/**
 * Builds a valid CNP from preferences. Every field you leave out is random.
 *
 * Generated numbers are structurally valid and may belong to a real person:
 * use them for tests and mock data only.
 */
declare function generate(options?: GenerateOptions): string;

declare const COUNTIES: readonly County[];

export { CONTROL_KEY, COUNTIES, type CnpErrorCode, type CnpInfo, type County, type CountyType, type DateInput, type GenerateOptions, type Sex, type ValidateOptions, type ValidationResult, computeControlDigit, generate, getCounty, isValid, parse, validate };
