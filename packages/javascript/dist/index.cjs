"use strict";
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

// src/index.ts
var src_exports = {};
__export(src_exports, {
  CONTROL_KEY: () => CONTROL_KEY,
  COUNTIES: () => COUNTIES,
  computeControlDigit: () => computeControlDigit,
  generate: () => generate,
  getCounty: () => getCounty,
  isValid: () => isValid,
  parse: () => parse,
  validate: () => validate
});
module.exports = __toCommonJS(src_exports);

// src/data/counties.ts
var COUNTIES = Object.freeze([
  Object.freeze({ code: "01", name: "Alba", iso3166_2: "RO-AB", type: "county", validUntil: null }),
  Object.freeze({ code: "02", name: "Arad", iso3166_2: "RO-AR", type: "county", validUntil: null }),
  Object.freeze({ code: "03", name: "Arge\u0219", iso3166_2: "RO-AG", type: "county", validUntil: null }),
  Object.freeze({ code: "04", name: "Bac\u0103u", iso3166_2: "RO-BC", type: "county", validUntil: null }),
  Object.freeze({ code: "05", name: "Bihor", iso3166_2: "RO-BH", type: "county", validUntil: null }),
  Object.freeze({ code: "06", name: "Bistri\u021Ba-N\u0103s\u0103ud", iso3166_2: "RO-BN", type: "county", validUntil: null }),
  Object.freeze({ code: "07", name: "Boto\u0219ani", iso3166_2: "RO-BT", type: "county", validUntil: null }),
  Object.freeze({ code: "08", name: "Bra\u0219ov", iso3166_2: "RO-BV", type: "county", validUntil: null }),
  Object.freeze({ code: "09", name: "Br\u0103ila", iso3166_2: "RO-BR", type: "county", validUntil: null }),
  Object.freeze({ code: "10", name: "Buz\u0103u", iso3166_2: "RO-BZ", type: "county", validUntil: null }),
  Object.freeze({ code: "11", name: "Cara\u0219-Severin", iso3166_2: "RO-CS", type: "county", validUntil: null }),
  Object.freeze({ code: "12", name: "Cluj", iso3166_2: "RO-CJ", type: "county", validUntil: null }),
  Object.freeze({ code: "13", name: "Constan\u021Ba", iso3166_2: "RO-CT", type: "county", validUntil: null }),
  Object.freeze({ code: "14", name: "Covasna", iso3166_2: "RO-CV", type: "county", validUntil: null }),
  Object.freeze({ code: "15", name: "D\xE2mbovi\u021Ba", iso3166_2: "RO-DB", type: "county", validUntil: null }),
  Object.freeze({ code: "16", name: "Dolj", iso3166_2: "RO-DJ", type: "county", validUntil: null }),
  Object.freeze({ code: "17", name: "Gala\u021Bi", iso3166_2: "RO-GL", type: "county", validUntil: null }),
  Object.freeze({ code: "18", name: "Gorj", iso3166_2: "RO-GJ", type: "county", validUntil: null }),
  Object.freeze({ code: "19", name: "Harghita", iso3166_2: "RO-HR", type: "county", validUntil: null }),
  Object.freeze({ code: "20", name: "Hunedoara", iso3166_2: "RO-HD", type: "county", validUntil: null }),
  Object.freeze({ code: "21", name: "Ialomi\u021Ba", iso3166_2: "RO-IL", type: "county", validUntil: null }),
  Object.freeze({ code: "22", name: "Ia\u0219i", iso3166_2: "RO-IS", type: "county", validUntil: null }),
  Object.freeze({ code: "23", name: "Ilfov", iso3166_2: "RO-IF", type: "county", validUntil: null }),
  Object.freeze({ code: "24", name: "Maramure\u0219", iso3166_2: "RO-MM", type: "county", validUntil: null }),
  Object.freeze({ code: "25", name: "Mehedin\u021Bi", iso3166_2: "RO-MH", type: "county", validUntil: null }),
  Object.freeze({ code: "26", name: "Mure\u0219", iso3166_2: "RO-MS", type: "county", validUntil: null }),
  Object.freeze({ code: "27", name: "Neam\u021B", iso3166_2: "RO-NT", type: "county", validUntil: null }),
  Object.freeze({ code: "28", name: "Olt", iso3166_2: "RO-OT", type: "county", validUntil: null }),
  Object.freeze({ code: "29", name: "Prahova", iso3166_2: "RO-PH", type: "county", validUntil: null }),
  Object.freeze({ code: "30", name: "Satu Mare", iso3166_2: "RO-SM", type: "county", validUntil: null }),
  Object.freeze({ code: "31", name: "S\u0103laj", iso3166_2: "RO-SJ", type: "county", validUntil: null }),
  Object.freeze({ code: "32", name: "Sibiu", iso3166_2: "RO-SB", type: "county", validUntil: null }),
  Object.freeze({ code: "33", name: "Suceava", iso3166_2: "RO-SV", type: "county", validUntil: null }),
  Object.freeze({ code: "34", name: "Teleorman", iso3166_2: "RO-TR", type: "county", validUntil: null }),
  Object.freeze({ code: "35", name: "Timi\u0219", iso3166_2: "RO-TM", type: "county", validUntil: null }),
  Object.freeze({ code: "36", name: "Tulcea", iso3166_2: "RO-TL", type: "county", validUntil: null }),
  Object.freeze({ code: "37", name: "Vaslui", iso3166_2: "RO-VS", type: "county", validUntil: null }),
  Object.freeze({ code: "38", name: "V\xE2lcea", iso3166_2: "RO-VL", type: "county", validUntil: null }),
  Object.freeze({ code: "39", name: "Vrancea", iso3166_2: "RO-VN", type: "county", validUntil: null }),
  Object.freeze({ code: "40", name: "Bucure\u0219ti", iso3166_2: "RO-B", type: "municipality", validUntil: null }),
  Object.freeze({ code: "41", name: "Bucure\u0219ti, Sectorul 1", iso3166_2: "RO-B", type: "sector", validUntil: null }),
  Object.freeze({ code: "42", name: "Bucure\u0219ti, Sectorul 2", iso3166_2: "RO-B", type: "sector", validUntil: null }),
  Object.freeze({ code: "43", name: "Bucure\u0219ti, Sectorul 3", iso3166_2: "RO-B", type: "sector", validUntil: null }),
  Object.freeze({ code: "44", name: "Bucure\u0219ti, Sectorul 4", iso3166_2: "RO-B", type: "sector", validUntil: null }),
  Object.freeze({ code: "45", name: "Bucure\u0219ti, Sectorul 5", iso3166_2: "RO-B", type: "sector", validUntil: null }),
  Object.freeze({ code: "46", name: "Bucure\u0219ti, Sectorul 6", iso3166_2: "RO-B", type: "sector", validUntil: null }),
  Object.freeze({ code: "47", name: "Bucure\u0219ti, Sectorul 7", iso3166_2: "RO-B", type: "sector", validUntil: "1979-08-03" }),
  Object.freeze({ code: "48", name: "Bucure\u0219ti, Sectorul 8", iso3166_2: "RO-B", type: "sector", validUntil: "1979-08-03" }),
  Object.freeze({ code: "51", name: "C\u0103l\u0103ra\u0219i", iso3166_2: "RO-CL", type: "county", validUntil: null }),
  Object.freeze({ code: "52", name: "Giurgiu", iso3166_2: "RO-GR", type: "county", validUntil: null }),
  Object.freeze({ code: "70", name: "Cod unic na\u021Bional (SIIEASC)", iso3166_2: null, type: "national", validUntil: null })
]);

// src/date.ts
var ISO_DATE = /^(\d{4})-(\d{2})-(\d{2})$/;
function isLeapYear(year) {
  return year % 4 === 0 && year % 100 !== 0 || year % 400 === 0;
}
function daysInMonth(year, month) {
  if (month === 2) return isLeapYear(year) ? 29 : 28;
  return [4, 6, 9, 11].includes(month) ? 30 : 31;
}
function isValidYmd({ year, month, day }) {
  return month >= 1 && month <= 12 && day >= 1 && day <= daysInMonth(year, month);
}
function ymdKey({ year, month, day }) {
  return year * 1e4 + month * 100 + day;
}
function formatYmd({ year, month, day }) {
  return `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}
function toYmd(input, label = "date") {
  if (input === void 0) return toYmd(/* @__PURE__ */ new Date(), label);
  if (input instanceof Date) {
    if (Number.isNaN(input.getTime())) throw new RangeError(`${label} is an invalid Date`);
    return { year: input.getFullYear(), month: input.getMonth() + 1, day: input.getDate() };
  }
  if (typeof input === "string") {
    const m = ISO_DATE.exec(input);
    const ymd = m ? { year: Number(m[1]), month: Number(m[2]), day: Number(m[3]) } : null;
    if (!ymd || !isValidYmd(ymd)) throw new RangeError(`${label} must be a real date in YYYY-MM-DD format, got "${input}"`);
    return ymd;
  }
  throw new TypeError(`${label} must be a Date or a YYYY-MM-DD string`);
}
function ageAt(birth, ref) {
  const hadBirthday = ref.month * 100 + ref.day >= birth.month * 100 + birth.day;
  return ref.year - birth.year - (hadBirthday ? 0 : 1);
}
var MS_PER_DAY = 864e5;
function toDayNumber({ year, month, day }) {
  const d = /* @__PURE__ */ new Date(0);
  d.setUTCFullYear(year, month - 1, day);
  return Math.floor(d.getTime() / MS_PER_DAY);
}
function fromDayNumber(n) {
  const d = new Date(n * MS_PER_DAY);
  return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() };
}
function minusYears(ymd, years) {
  const year = ymd.year - years;
  return { year, month: ymd.month, day: Math.min(ymd.day, daysInMonth(year, ymd.month)) };
}

// src/cnp.ts
var CONTROL_KEY = "279146358279";
var COUNTY_BY_CODE = new Map(COUNTIES.map((c) => [c.code, c]));
function getCounty(code) {
  return COUNTY_BY_CODE.get(code);
}
function computeControlDigit(first12) {
  if (typeof first12 !== "string" || !/^\d{12}$/.test(first12)) {
    throw new TypeError("computeControlDigit expects exactly 12 digits as a string");
  }
  let sum = 0;
  for (let i = 0; i < 12; i++) sum += Number(first12[i]) * Number(CONTROL_KEY[i]);
  const remainder = sum % 11;
  return remainder === 10 ? 1 : remainder;
}
var CENTURY_BY_S = { "1": 1900, "2": 1900, "3": 1800, "4": 1800, "5": 2e3, "6": 2e3 };
var MESSAGES = {
  NOT_A_STRING: "A CNP must be passed as a string.",
  INVALID_LENGTH: "A CNP has exactly 13 digits.",
  NON_DIGIT: "A CNP contains only the digits 0-9 (no spaces or separators).",
  INVALID_SEX_DIGIT: "The first digit (S) must be between 1 and 8.",
  NIF_NOT_CNP: "A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP.",
  INVALID_DATE: "Digits 2-7 (YYMMDD) are not a real calendar date.",
  FUTURE_DATE: "The birth date is in the future.",
  INVALID_COUNTY: "Digits 8-9 (JJ) are not a known county code.",
  COUNTY_NOT_VALID_FOR_DATE: "This county code was no longer in use on the encoded birth date.",
  INVALID_SEQUENCE: "Digits 10-12 (NNN) must be between 001 and 999.",
  INVALID_CONTROL_DIGIT: "The control digit (last digit) does not match."
};
var fail = (error) => ({ ok: false, error });
function inferResidentYear(yy, month, day, ref) {
  const base = ref.year - ref.year % 100;
  for (const year of [base + yy, base - 100 + yy]) {
    const candidate = { year, month, day };
    if (isValidYmd(candidate) && ymdKey(candidate) <= ymdKey(ref)) return year;
  }
  return base - 100 + yy;
}
function analyze(cnp, options) {
  if (typeof cnp !== "string") return fail("NOT_A_STRING");
  if (cnp.length !== 13) return fail("INVALID_LENGTH");
  if (!/^\d{13}$/.test(cnp)) return fail("NON_DIGIT");
  const ref = toYmd(options.referenceDate, "referenceDate");
  const s = cnp[0];
  if (s === "9") return fail("NIF_NOT_CNP");
  if (s === "0") return fail("INVALID_SEX_DIGIT");
  const resident = s === "7" || s === "8";
  const sex = Number(s) % 2 === 1 ? "male" : "female";
  const yy = Number(cnp.slice(1, 3));
  const month = Number(cnp.slice(3, 5));
  const day = Number(cnp.slice(5, 7));
  const year = resident ? inferResidentYear(yy, month, day, ref) : CENTURY_BY_S[s] + yy;
  const birth = { year, month, day };
  if (!isValidYmd(birth)) return fail("INVALID_DATE");
  if (ymdKey(birth) > ymdKey(ref)) return fail("FUTURE_DATE");
  const county = getCounty(cnp.slice(7, 9));
  if (!county) return fail("INVALID_COUNTY");
  if (county.validUntil !== null && formatYmd(birth) > county.validUntil) return fail("COUNTY_NOT_VALID_FOR_DATE");
  const sequence = Number(cnp.slice(9, 12));
  if (sequence === 0) return fail("INVALID_SEQUENCE");
  const controlDigit = Number(cnp[12]);
  if (computeControlDigit(cnp.slice(0, 12)) !== controlDigit) return fail("INVALID_CONTROL_DIGIT");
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
      controlDigit
    })
  };
}
function validate(cnp, options = {}) {
  const result = analyze(cnp, options);
  if (result.ok) return { valid: true };
  return { valid: false, error: result.error, message: MESSAGES[result.error] };
}
function isValid(cnp, options = {}) {
  return analyze(cnp, options).ok;
}
function parse(cnp, options = {}) {
  const result = analyze(cnp, options);
  return result.ok ? result.info : null;
}

// src/generate.ts
var MIN_BIRTH = { year: 1800, month: 1, day: 1 };
var MAX_ATTEMPTS = 1e3;
var pad = (n, width) => String(n).padStart(width, "0");
function pick(items, random) {
  return items[Math.floor(random() * items.length)];
}
function randomInt(min, max, random) {
  return min + Math.floor(random() * (max - min + 1));
}
function checkInt(value, min, max, label) {
  if (!Number.isInteger(value) || value < min || value > max) {
    throw new RangeError(`${label} must be an integer between ${min} and ${max}, got ${value}`);
  }
}
function sexDigit(sex, year, resident) {
  const offset = sex === "male" ? 1 : 2;
  if (resident) return 6 + offset;
  if (year >= 1800 && year <= 1899) return 2 + offset;
  if (year >= 1900 && year <= 1999) return offset;
  if (year >= 2e3 && year <= 2099) return 4 + offset;
  throw new RangeError(`A CNP can only encode birth years 1800-2099, got ${year}`);
}
function randomBirthDate(ref, minAge, maxAge, random) {
  const latest = toDayNumber(minusYears(ref, minAge));
  const earliest = Math.max(toDayNumber(minusYears(ref, maxAge + 1)) + 1, toDayNumber(MIN_BIRTH));
  if (earliest > latest) throw new RangeError("No birth date in 1800-01-01 or later fits the requested age range");
  return fromDayNumber(randomInt(earliest, latest, random));
}
function generate(options = {}) {
  const random = options.random ?? Math.random;
  const ref = toYmd(options.referenceDate, "referenceDate");
  const resident = options.resident ?? false;
  const sex = options.sex ?? pick(["male", "female"], random);
  if (sex !== "male" && sex !== "female") throw new RangeError(`sex must be "male" or "female", got "${String(sex)}"`);
  const minAge = options.minAge ?? 0;
  const maxAge = options.maxAge ?? 100;
  checkInt(minAge, 0, 300, "minAge");
  checkInt(maxAge, minAge, 300, "maxAge");
  let county;
  if (options.county !== void 0) {
    county = getCounty(options.county);
    if (!county) throw new RangeError(`Unknown county code "${options.county}"`);
  }
  if (options.sequence !== void 0) checkInt(options.sequence, 1, 999, "sequence");
  const fixedDate = options.birthDate !== void 0 ? toYmd(options.birthDate, "birthDate") : void 0;
  if (fixedDate && ymdKey(fixedDate) > ymdKey(ref)) throw new RangeError("birthDate is after referenceDate");
  for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
    const birth = fixedDate ?? randomBirthDate(ref, minAge, maxAge, random);
    const s = sexDigit(sex, birth.year, resident);
    const birthIso = formatYmd(birth);
    if (resident) {
      const inferredYear = inferResidentYear(birth.year % 100, birth.month, birth.day, ref);
      if (inferredYear !== birth.year) {
        if (!fixedDate) continue;
        throw new RangeError(
          `Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates from the last 100 years can be represented: ${birthIso} would read back as ${formatYmd({ ...birth, year: inferredYear })}.`
        );
      }
    }
    const jj = county ?? pick(COUNTIES.filter((c) => c.code !== "70" && (c.validUntil === null || birthIso <= c.validUntil)), random);
    if (jj.validUntil !== null && birthIso > jj.validUntil) {
      if (!fixedDate) continue;
      throw new RangeError(`County code ${jj.code} (${jj.name}) is only valid for births up to ${jj.validUntil}`);
    }
    const nnn = options.sequence ?? randomInt(1, 999, random);
    const first12 = `${s}${pad(birth.year % 100, 2)}${pad(birth.month, 2)}${pad(birth.day, 2)}${jj.code}${pad(nnn, 3)}`;
    const cnp = first12 + computeControlDigit(first12);
    if (parse(cnp, { referenceDate: formatYmd(ref) })?.birthDate !== birthIso) {
      throw new Error(`Internal error: generated an invalid CNP (${cnp}). Please report this.`);
    }
    return cnp;
  }
  throw new RangeError("Could not generate a CNP that fits the requested age range, county and resident status");
}
// Annotate the CommonJS export names for ESM import in node:
0 && (module.exports = {
  CONTROL_KEY,
  COUNTIES,
  computeControlDigit,
  generate,
  getCounty,
  isValid,
  parse,
  validate
});
