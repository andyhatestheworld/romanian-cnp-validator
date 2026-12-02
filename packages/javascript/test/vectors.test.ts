import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { isValid, parse, validate } from '../src/index.js';

interface Vectors {
  referenceDate: string;
  valid: { cnp: string; description: string; expected: Record<string, unknown> }[];
  invalid: { cnp: string; description: string; error: string }[];
}

const vectors: Vectors = JSON.parse(
  readFileSync(new URL('../../../spec/test-vectors.json', import.meta.url), 'utf8'),
);
const options = { referenceDate: vectors.referenceDate };

describe('shared test vectors: valid', () => {
  it.each(vectors.valid)('$cnp - $description', ({ cnp, expected }) => {
    expect(validate(cnp, options)).toEqual({ valid: true });
    expect(isValid(cnp, options)).toBe(true);
    const info = parse(cnp, options)!;
    expect({
      sex: info.sex,
      birthDate: info.birthDate,
      centuryInferred: info.centuryInferred,
      resident: info.resident,
      countyCode: info.county.code,
      sequence: info.sequence,
    }).toEqual(expected);
  });
});

describe('shared test vectors: invalid', () => {
  it.each(vectors.invalid)('$cnp - $description', ({ cnp, error }) => {
    const result = validate(cnp, options);
    expect(result.valid).toBe(false);
    expect(result.valid === false && result.error).toBe(error);
    expect(isValid(cnp, options)).toBe(false);
    expect(parse(cnp, options)).toBeNull();
  });
});
