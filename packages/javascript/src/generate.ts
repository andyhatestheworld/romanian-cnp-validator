import { COUNTIES } from './data/counties.js';
import { computeControlDigit, getCounty, inferResidentYear, parse } from './cnp.js';
import { formatYmd, fromDayNumber, minusYears, toDayNumber, toYmd, ymdKey, type Ymd } from './date.js';
import type { County, GenerateOptions } from './types.js';

const MIN_BIRTH: Ymd = { year: 1800, month: 1, day: 1 };
const MAX_ATTEMPTS = 1000;

const pad = (n: number, width: number) => String(n).padStart(width, '0');

function pick<T>(items: readonly T[], random: () => number): T {
  return items[Math.floor(random() * items.length)]!;
}

function randomInt(min: number, max: number, random: () => number): number {
  return min + Math.floor(random() * (max - min + 1));
}

function checkInt(value: number, min: number, max: number, label: string): void {
  if (!Number.isInteger(value) || value < min || value > max) {
    throw new RangeError(`${label} must be an integer between ${min} and ${max}, got ${value}`);
  }
}

function sexDigit(sex: 'male' | 'female', year: number, resident: boolean): number {
  const offset = sex === 'male' ? 1 : 2;
  if (resident) return 6 + offset;
  if (year >= 1800 && year <= 1899) return 2 + offset;
  if (year >= 1900 && year <= 1999) return offset;
  if (year >= 2000 && year <= 2099) return 4 + offset;
  throw new RangeError(`A CNP can only encode birth years 1800-2099, got ${year}`);
}

/** A random birth date whose age at `ref` is within [minAge, maxAge]. */
function randomBirthDate(ref: Ymd, minAge: number, maxAge: number, random: () => number): Ymd {
  const latest = toDayNumber(minusYears(ref, minAge));
  const earliest = Math.max(toDayNumber(minusYears(ref, maxAge + 1)) + 1, toDayNumber(MIN_BIRTH));
  if (earliest > latest) throw new RangeError('No birth date in 1800-01-01 or later fits the requested age range');
  return fromDayNumber(randomInt(earliest, latest, random));
}

/**
 * Builds a valid CNP from preferences. Every field you leave out is random.
 *
 * Generated numbers are structurally valid and may belong to a real person:
 * use them for tests and mock data only.
 */
export function generate(options: GenerateOptions = {}): string {
  const random = options.random ?? Math.random;
  const ref = toYmd(options.referenceDate, 'referenceDate');
  const resident = options.resident ?? false;
  const sex = options.sex ?? pick(['male', 'female'] as const, random);
  if (sex !== 'male' && sex !== 'female') throw new RangeError(`sex must be "male" or "female", got "${String(sex)}"`);

  const minAge = options.minAge ?? 0;
  const maxAge = options.maxAge ?? 100;
  checkInt(minAge, 0, 300, 'minAge');
  checkInt(maxAge, minAge, 300, 'maxAge');

  let county: County | undefined;
  if (options.county !== undefined) {
    county = getCounty(options.county);
    if (!county) throw new RangeError(`Unknown county code "${options.county}"`);
  }
  if (options.sequence !== undefined) checkInt(options.sequence, 1, 999, 'sequence');

  const fixedDate = options.birthDate !== undefined ? toYmd(options.birthDate, 'birthDate') : undefined;
  if (fixedDate && ymdKey(fixedDate) > ymdKey(ref)) throw new RangeError('birthDate is after referenceDate');

  // Foreign residents (S = 7/8) carry no century, so only birth dates whose year
  // is inferred correctly are usable; for random dates we simply draw again.
  for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
    const birth = fixedDate ?? randomBirthDate(ref, minAge, maxAge, random);
    const s = sexDigit(sex, birth.year, resident);
    const birthIso = formatYmd(birth);

    if (resident) {
      const inferredYear = inferResidentYear(birth.year % 100, birth.month, birth.day, ref);
      if (inferredYear !== birth.year) {
        if (!fixedDate) continue;
        throw new RangeError(
          `Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates from the last 100 years ` +
            `can be represented: ${birthIso} would read back as ${formatYmd({ ...birth, year: inferredYear })}.`,
        );
      }
    }

    const jj = county ?? pick(COUNTIES.filter((c) => c.code !== '70' && (c.validUntil === null || birthIso <= c.validUntil)), random);
    if (jj.validUntil !== null && birthIso > jj.validUntil) {
      if (!fixedDate) continue; // random date too recent for this county: draw another one
      throw new RangeError(`County code ${jj.code} (${jj.name}) is only valid for births up to ${jj.validUntil}`);
    }

    const nnn = options.sequence ?? randomInt(1, 999, random);
    const first12 = `${s}${pad(birth.year % 100, 2)}${pad(birth.month, 2)}${pad(birth.day, 2)}${jj.code}${pad(nnn, 3)}`;
    const cnp = first12 + computeControlDigit(first12);

    // Safety net: never hand out a number that our own validator rejects.
    if (parse(cnp, { referenceDate: formatYmd(ref) })?.birthDate !== birthIso) {
      throw new Error(`Internal error: generated an invalid CNP (${cnp}). Please report this.`);
    }
    return cnp;
  }
  throw new RangeError('Could not generate a CNP that fits the requested age range, county and resident status');
}
