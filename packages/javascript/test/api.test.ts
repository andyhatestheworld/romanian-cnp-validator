// Mirrors packages/python/tests/test_api.py one-to-one: keep the two files in sync.
import { describe, expect, it } from 'vitest';
import {
  CONTROL_KEY,
  COUNTIES,
  computeControlDigit,
  generate,
  getCounty,
  isValid,
  parse,
  validate,
  type GenerateOptions,
  type Sex,
} from '../src/index.js';

const REF = '2026-12-01';

/** Small deterministic PRNG (mulberry32) so failures are reproducible. */
function seeded(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---- computeControlDigit ------------------------------------------------------

describe('computeControlDigit', () => {
  it('applies the 279146358279 weights', () => {
    // 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
    expect(CONTROL_KEY).toBe('279146358279');
    expect(computeControlDigit('190010112001')).toBe(3);
  });

  it('turns remainder 10 into 1', () => {
    expect(computeControlDigit('190010112003')).toBe(1);
  });

  it.each(['19001011200', '1900101120011', '19001011200A', 190010112001])('rejects anything but 12 digits: %s', (bad) => {
    expect(() => computeControlDigit(bad as string)).toThrow(TypeError);
  });
});

// ---- validate / isValid ---------------------------------------------------------

describe('validate', () => {
  it.each([
    ['a number', 1900101120013],
    ['null', null],
    ['a String object', new String('1900101120013')],
  ])('rejects non-strings: %s', (_label, bad) => {
    expect(validate(bad)).toMatchObject({ valid: false, error: 'NOT_A_STRING' });
  });

  it('returns valid: true, or an error code with a message', () => {
    expect(validate('1900101120013', { referenceDate: REF })).toEqual({ valid: true });
    const result = validate('1900101120014', { referenceDate: REF });
    expect(result.valid).toBe(false);
    expect(result.valid === false && result.message).toMatch(/control digit/);
    expect(result.valid === false && result.error).toBe('INVALID_CONTROL_DIGIT');
  });

  it('accepts a Date (with a time) or a string as referenceDate', () => {
    for (const referenceDate of [new Date(2026, 11, 1), new Date(2026, 11, 1, 23, 59), REF]) {
      expect(isValid('5000229400502', { referenceDate })).toBe(true);
    }
  });

  it.each(['2026-02-30', '2026-1-1', '20261201', 'not a date'])('rejects a malformed referenceDate: %s', (bad) => {
    expect(() => validate('5000229400502', { referenceDate: bad })).toThrow(RangeError);
  });

  it('uses today when referenceDate is omitted', () => {
    expect(isValid(generate())).toBe(true);
  });
});

// ---- parse --------------------------------------------------------------------

describe('parse', () => {
  it('returns every component', () => {
    expect(parse('2851231431232', { referenceDate: REF })).toEqual({
      cnp: '2851231431232',
      sex: 'female',
      birthDate: '1985-12-31',
      year: 1985,
      month: 12,
      day: 31,
      age: 40,
      centuryInferred: false,
      resident: false,
      county: getCounty('43'),
      sequence: 123,
      controlDigit: 2,
    });
    expect(getCounty('43')!.name).toBe('București, Sectorul 3');
  });

  it('computes age around the birthday', () => {
    expect(parse('1900101120013', { referenceDate: '2026-12-31' })!.age).toBe(36);
    expect(parse('1900101120013', { referenceDate: '2027-01-01' })!.age).toBe(37);
  });

  it('labels the national code 70', () => {
    expect(parse('6240615700018', { referenceDate: REF })!.county).toMatchObject({
      code: '70',
      type: 'national',
      iso3166_2: null,
    });
  });

  it('returns an immutable result', () => {
    const info = parse('1900101120013', { referenceDate: REF })!;
    expect(Object.isFrozen(info)).toBe(true);
    expect(() => {
      (info as { sex: Sex }).sex = 'female';
    }).toThrow(TypeError);
  });
});

// ---- counties -------------------------------------------------------------------

describe('COUNTIES', () => {
  it('has 41 counties, Bucharest, 8 sectors and code 70', () => {
    expect(COUNTIES).toHaveLength(51);
    expect(COUNTIES.filter((c) => c.type === 'county')).toHaveLength(41);
    expect(getCounty('47')!.validUntil).toBe('1979-08-03');
    expect(getCounty('99')).toBeUndefined();
  });

  it('cannot be modified', () => {
    expect(Object.isFrozen(COUNTIES)).toBe(true);
    expect(Object.isFrozen(COUNTIES[0])).toBe(true);
  });
});

// ---- generate -------------------------------------------------------------------

describe('generate', () => {
  it('always produces CNPs that validate and honour the options (property test)', () => {
    const random = seeded(42);
    for (let i = 0; i < 5000; i++) {
      const resident = i % 4 === 0;
      const sex: Sex = i % 2 === 0 ? 'male' : 'female';
      const cnp = generate({ sex, resident, maxAge: resident ? 99 : 120, referenceDate: REF, random });
      const info = parse(cnp, { referenceDate: REF });
      expect(info, cnp).not.toBeNull();
      expect(info!.sex).toBe(sex);
      expect(info!.resident).toBe(resident);
      expect(info!.county.code).not.toBe('70');
    }
  });

  it('is reproducible with a seed', () => {
    const run = () => {
      const random = seeded(7);
      return [1, 2, 3].map(() => generate({ referenceDate: REF, random }));
    };
    expect(run()).toEqual(run());
  });

  it('respects an exact birth date, county and sequence', () => {
    const cnp = generate({ sex: 'female', birthDate: '2000-02-29', county: '12', sequence: 7, referenceDate: REF });
    expect(cnp.slice(0, 12)).toBe('600022912007');
    expect(parse(cnp, { referenceDate: REF })!.birthDate).toBe('2000-02-29');
  });

  it('respects the age range', () => {
    const random = seeded(7);
    for (let i = 0; i < 1000; i++) {
      const info = parse(generate({ minAge: 18, maxAge: 25, referenceDate: REF, random }), { referenceDate: REF });
      expect(info).not.toBeNull();
      expect(info!.age).toBeGreaterThanOrEqual(18);
      expect(info!.age).toBeLessThanOrEqual(25);
    }
  });

  it.each<[GenerateOptions, string]>([
    [{ sex: 'male', birthDate: '1850-06-01' }, '3'],
    [{ sex: 'female', birthDate: '1950-06-01' }, '2'],
    [{ sex: 'male', birthDate: '2010-06-01' }, '5'],
    [{ sex: 'female', birthDate: new Date(2010, 5, 1), resident: true }, '8'],
  ])('uses the right century digit: %o', (options, firstDigit) => {
    expect(generate({ referenceDate: REF, ...options })[0]).toBe(firstDigit);
  });

  it('only uses the defunct sectors 7 and 8 before 4 August 1979', () => {
    expect(() => generate({ birthDate: '1979-08-04', county: '47', referenceDate: REF })).toThrow(/1979-08-03/);
    expect(isValid(generate({ birthDate: '1979-08-03', county: '48', referenceDate: REF }), { referenceDate: REF })).toBe(true);
    // Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
    const random = seeded(3);
    for (let i = 0; i < 200; i++) {
      expect(isValid(generate({ county: '47', referenceDate: REF, random }), { referenceDate: REF })).toBe(true);
    }
    expect(() => generate({ county: '47', maxAge: 30, referenceDate: REF })).toThrow(/Could not generate/);
  });

  it('refuses resident dates that cannot round-trip', () => {
    expect(() => generate({ resident: true, birthDate: '1920-01-01', referenceDate: REF })).toThrow(/2020-01-01/);
    // Regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
    expect(() => generate({ resident: true, birthDate: '1920-01-01', county: '47', referenceDate: REF })).toThrow(/2020-01-01/);
  });

  it.each<GenerateOptions>([
    { county: '99' },
    { sequence: 0 },
    { sequence: 1000 },
    { minAge: 30, maxAge: 20 },
    { birthDate: '2030-01-01', referenceDate: REF },
    { birthDate: '1799-12-31', referenceDate: '1850-01-01' },
    { sex: 'other' as Sex },
  ])('rejects bad options: %o', (options) => {
    expect(() => generate(options)).toThrow(RangeError);
  });
});
