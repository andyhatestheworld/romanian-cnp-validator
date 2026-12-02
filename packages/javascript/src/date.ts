import type { DateInput } from './types.js';

/** A plain calendar date, free of time zones. */
export interface Ymd {
  year: number;
  month: number;
  day: number;
}

const ISO_DATE = /^(\d{4})-(\d{2})-(\d{2})$/;

export function isLeapYear(year: number): boolean {
  return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
}

export function daysInMonth(year: number, month: number): number {
  if (month === 2) return isLeapYear(year) ? 29 : 28;
  return [4, 6, 9, 11].includes(month) ? 30 : 31;
}

export function isValidYmd({ year, month, day }: Ymd): boolean {
  return month >= 1 && month <= 12 && day >= 1 && day <= daysInMonth(year, month);
}

/** Sortable integer: 2026-12-01 -> 20261201. */
export function ymdKey({ year, month, day }: Ymd): number {
  return year * 10000 + month * 100 + day;
}

export function formatYmd({ year, month, day }: Ymd): string {
  return `${String(year).padStart(4, '0')}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
}

export function toYmd(input: DateInput | undefined, label = 'date'): Ymd {
  if (input === undefined) return toYmd(new Date(), label);
  if (input instanceof Date) {
    if (Number.isNaN(input.getTime())) throw new RangeError(`${label} is an invalid Date`);
    return { year: input.getFullYear(), month: input.getMonth() + 1, day: input.getDate() };
  }
  if (typeof input === 'string') {
    const m = ISO_DATE.exec(input);
    const ymd = m ? { year: Number(m[1]), month: Number(m[2]), day: Number(m[3]) } : null;
    if (!ymd || !isValidYmd(ymd)) throw new RangeError(`${label} must be a real date in YYYY-MM-DD format, got "${input}"`);
    return ymd;
  }
  throw new TypeError(`${label} must be a Date or a YYYY-MM-DD string`);
}

/** Full years between `birth` and `ref`. */
export function ageAt(birth: Ymd, ref: Ymd): number {
  const hadBirthday = ref.month * 100 + ref.day >= birth.month * 100 + birth.day;
  return ref.year - birth.year - (hadBirthday ? 0 : 1);
}

const MS_PER_DAY = 86_400_000;

export function toDayNumber({ year, month, day }: Ymd): number {
  const d = new Date(0);
  d.setUTCFullYear(year, month - 1, day);
  return Math.floor(d.getTime() / MS_PER_DAY);
}

export function fromDayNumber(n: number): Ymd {
  const d = new Date(n * MS_PER_DAY);
  return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() };
}

/** The same calendar day `years` earlier; 29 Feb falls back to 28 Feb. */
export function minusYears(ymd: Ymd, years: number): Ymd {
  const year = ymd.year - years;
  return { year, month: ymd.month, day: Math.min(ymd.day, daysInMonth(year, ymd.month)) };
}
