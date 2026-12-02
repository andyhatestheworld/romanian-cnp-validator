import { COUNTIES } from './data/counties.js';
import { ageAt, formatYmd, isValidYmd, toYmd, ymdKey, type Ymd } from './date.js';
import type { CnpErrorCode, CnpInfo, County, Sex, ValidateOptions, ValidationResult } from './types.js';

/** The "magic number": weights applied to the first 12 digits. */
export const CONTROL_KEY = '279146358279';

const COUNTY_BY_CODE: ReadonlyMap<string, County> = new Map(COUNTIES.map((c) => [c.code, c]));

/** Looks up a JJ code ("01" to "52", "70"). Returns undefined for unknown codes. */
export function getCounty(code: string): County | undefined {
  return COUNTY_BY_CODE.get(code);
}

/**
 * Computes the control digit (C) for the first 12 digits of a CNP:
 * multiply each digit by its weight in 279146358279, add everything up,
 * take the remainder of the division by 11; a remainder of 10 becomes 1.
 */
export function computeControlDigit(first12: string): number {
  if (typeof first12 !== 'string' || !/^\d{12}$/.test(first12)) {
    throw new TypeError('computeControlDigit expects exactly 12 digits as a string');
  }
  let sum = 0;
  for (let i = 0; i < 12; i++) sum += Number(first12[i]) * Number(CONTROL_KEY[i]);
  const remainder = sum % 11;
  return remainder === 10 ? 1 : remainder;
}

const CENTURY_BY_S: Readonly<Record<string, number>> = { '1': 1900, '2': 1900, '3': 1800, '4': 1800, '5': 2000, '6': 2000 };

const MESSAGES: Readonly<Record<CnpErrorCode, string>> = {
  NOT_A_STRING: 'A CNP must be passed as a string.',
  INVALID_LENGTH: 'A CNP has exactly 13 digits.',
  NON_DIGIT: 'A CNP contains only the digits 0-9 (no spaces or separators).',
  INVALID_SEX_DIGIT: 'The first digit (S) must be between 1 and 8.',
  NIF_NOT_CNP: 'A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP.',
  INVALID_DATE: 'Digits 2-7 (YYMMDD) are not a real calendar date.',
  FUTURE_DATE: 'The birth date is in the future.',
  INVALID_COUNTY: 'Digits 8-9 (JJ) are not a known county code.',
  COUNTY_NOT_VALID_FOR_DATE: 'This county code was no longer in use on the encoded birth date.',
  INVALID_SEQUENCE: 'Digits 10-12 (NNN) must be between 001 and 999.',
  INVALID_CONTROL_DIGIT: 'The control digit (last digit) does not match.',
};

type Analysis = { ok: false; error: CnpErrorCode } | { ok: true; info: CnpInfo };

const fail = (error: CnpErrorCode): Analysis => ({ ok: false, error });

/**
 * Resolves the full year for foreign residents (S = 7/8), whose CNP carries no
 * century: the most recent year ending in `yy` that does not put the birth
 * date after `ref`. Internal: not exported from the package entry point.
 */
export function inferResidentYear(yy: number, month: number, day: number, ref: Ymd): number {
  const base = ref.year - (ref.year % 100);
  for (const year of [base + yy, base - 100 + yy]) {
    const candidate = { year, month, day };
    if (isValidYmd(candidate) && ymdKey(candidate) <= ymdKey(ref)) return year;
  }
  // Not a valid date in either century (e.g. 31 Feb): fall through to the date check.
  return base - 100 + yy;
}

function analyze(cnp: unknown, options: ValidateOptions): Analysis {
  if (typeof cnp !== 'string') return fail('NOT_A_STRING');
  if (cnp.length !== 13) return fail('INVALID_LENGTH');
  if (!/^\d{13}$/.test(cnp)) return fail('NON_DIGIT');

  const ref = toYmd(options.referenceDate, 'referenceDate');
  const s = cnp[0]!;
  if (s === '9') return fail('NIF_NOT_CNP');
  if (s === '0') return fail('INVALID_SEX_DIGIT');

  const resident = s === '7' || s === '8';
  const sex: Sex = Number(s) % 2 === 1 ? 'male' : 'female';
  const yy = Number(cnp.slice(1, 3));
  const month = Number(cnp.slice(3, 5));
  const day = Number(cnp.slice(5, 7));
  const year = resident ? inferResidentYear(yy, month, day, ref) : CENTURY_BY_S[s]! + yy;
  const birth = { year, month, day };

  if (!isValidYmd(birth)) return fail('INVALID_DATE');
  if (ymdKey(birth) > ymdKey(ref)) return fail('FUTURE_DATE');

  const county = getCounty(cnp.slice(7, 9));
  if (!county) return fail('INVALID_COUNTY');
  if (county.validUntil !== null && formatYmd(birth) > county.validUntil) return fail('COUNTY_NOT_VALID_FOR_DATE');

  const sequence = Number(cnp.slice(9, 12));
  if (sequence === 0) return fail('INVALID_SEQUENCE');

  const controlDigit = Number(cnp[12]);
  if (computeControlDigit(cnp.slice(0, 12)) !== controlDigit) return fail('INVALID_CONTROL_DIGIT');

  return {
    ok: true,
    info: Object.freeze({
      cnp,
      sex,
      birthDate: formatYmd(birth),
      year,
      month,
      day,
      age: ageAt(birth, ref),
      centuryInferred: resident,
      resident,
      county,
      sequence,
      controlDigit,
    }),
  };
}

/** Full validation with a machine-readable reason on failure. */
export function validate(cnp: unknown, options: ValidateOptions = {}): ValidationResult {
  const result = analyze(cnp, options);
  if (result.ok) return { valid: true };
  return { valid: false, error: result.error, message: MESSAGES[result.error] };
}

/** True when `cnp` is a valid Romanian CNP. */
export function isValid(cnp: unknown, options: ValidateOptions = {}): boolean {
  return analyze(cnp, options).ok;
}

/** Extracts everything a valid CNP encodes. Returns null when the CNP is invalid (use `validate` to learn why). */
export function parse(cnp: unknown, options: ValidateOptions = {}): CnpInfo | null {
  const result = analyze(cnp, options);
  return result.ok ? result.info : null;
}
