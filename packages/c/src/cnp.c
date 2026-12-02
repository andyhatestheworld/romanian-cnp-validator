/*
 * romanian-cnp-validator, C11 implementation.
 * MIT License, Copyright (c) 2026 Andrei-Florin Opriș
 */
#include "romanian_cnp/cnp.h"

#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

/* Defined in cnp_counties.c (generated from spec/counties.json). */
extern const cnp_county cnp_internal_counties[];
extern const size_t cnp_internal_county_count;

#define MAX_ATTEMPTS 1000

/* ---- dates ------------------------------------------------------------------- */

static bool is_leap_year(int year) {
    return (year % 4 == 0 && year % 100 != 0) || year % 400 == 0;
}

static int days_in_month(int year, int month) {
    static const int days[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    return month == 2 && is_leap_year(year) ? 29 : days[month - 1];
}

static bool is_real_date(int year, int month, int day) {
    return year >= 1 && month >= 1 && month <= 12 && day >= 1 && day <= days_in_month(year, month);
}

/* Sortable integer: 2026-12-01 -> 20261201. */
static long date_key(cnp_date d) {
    return (long)d.year * 10000L + d.month * 100L + d.day;
}

/* Days since 1970-01-01 in the proleptic Gregorian calendar (H. Hinnant's algorithm). */
static long days_from_civil(cnp_date d) {
    int y = d.year - (d.month <= 2);
    long era = (y >= 0 ? y : y - 399) / 400;
    long yoe = y - era * 400;
    long doy = (153L * (d.month + (d.month > 2 ? -3 : 9)) + 2) / 5 + d.day - 1;
    long doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return era * 146097 + doe - 719468;
}

static cnp_date civil_from_days(long z) {
    z += 719468;
    long era = (z >= 0 ? z : z - 146096) / 146097;
    long doe = z - era * 146097;
    long yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    long doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    long mp = (5 * doy + 2) / 153;
    cnp_date d;
    d.day = (int)(doy - (153 * mp + 2) / 5 + 1);
    d.month = (int)(mp < 10 ? mp + 3 : mp - 9);
    d.year = (int)(yoe + era * 400 + (d.month <= 2));
    return d;
}

static int age_at(cnp_date birth, cnp_date ref) {
    bool had_birthday = ref.month * 100 + ref.day >= birth.month * 100 + birth.day;
    return ref.year - birth.year - (had_birthday ? 0 : 1);
}

/* The same calendar day `years` earlier; 29 February falls back to 28 February. */
static cnp_date minus_years(cnp_date d, int years) {
    cnp_date r = {d.year - years, d.month, d.day};
    int max_day = days_in_month(r.year, r.month);
    if (r.day > max_day) r.day = max_day;
    return r;
}

bool cnp_date_parse(const char *text, cnp_date *out) {
    if (text == NULL || strlen(text) != 10 || text[4] != '-' || text[7] != '-') return false;
    for (int i = 0; i < 10; i++) {
        if (i != 4 && i != 7 && (text[i] < '0' || text[i] > '9')) return false;
    }
    cnp_date d;
    d.year = (text[0] - '0') * 1000 + (text[1] - '0') * 100 + (text[2] - '0') * 10 + (text[3] - '0');
    d.month = (text[5] - '0') * 10 + (text[6] - '0');
    d.day = (text[8] - '0') * 10 + (text[9] - '0');
    if (!is_real_date(d.year, d.month, d.day)) return false;
    if (out != NULL) *out = d;
    return true;
}

/* Writes the last `width` decimal digits of a non-negative value, zero-padded. */
static void put_digits(char *dst, int value, int width) {
    if (value < 0) value = -value;
    for (int i = width - 1; i >= 0; i--) {
        dst[i] = (char)('0' + value % 10);
        value /= 10;
    }
}

void cnp_date_format(cnp_date date, char buf[11]) {
    put_digits(buf, date.year, 4);
    buf[4] = '-';
    put_digits(buf + 5, date.month, 2);
    buf[7] = '-';
    put_digits(buf + 8, date.day, 2);
    buf[10] = '\0';
}

cnp_date cnp_today(void) {
    time_t now = time(NULL);
    struct tm tm;
#ifdef _WIN32
    localtime_s(&tm, &now);
#else
    localtime_r(&now, &tm);
#endif
    cnp_date d = {tm.tm_year + 1900, tm.tm_mon + 1, tm.tm_mday};
    return d;
}

/* NULL means today; returns false for a date that does not exist. */
static bool resolve_reference(const cnp_date *reference_date, cnp_date *out) {
    if (reference_date == NULL) {
        *out = cnp_today();
        return true;
    }
    if (!is_real_date(reference_date->year, reference_date->month, reference_date->day)) return false;
    *out = *reference_date;
    return true;
}

/* ---- counties --------------------------------------------------------------------- */

const cnp_county *cnp_get_county(const char *code) {
    if (code == NULL) return NULL;
    for (size_t i = 0; i < cnp_internal_county_count; i++) {
        if (strcmp(cnp_internal_counties[i].code, code) == 0) return &cnp_internal_counties[i];
    }
    return NULL;
}

const cnp_county *cnp_counties(size_t *count) {
    if (count != NULL) *count = cnp_internal_county_count;
    return cnp_internal_counties;
}

static bool county_valid_for(const cnp_county *county, cnp_date birth) {
    return county->valid_until.year == 0 || date_key(birth) <= date_key(county->valid_until);
}

/* ---- errors -------------------------------------------------------------------------- */

const char *cnp_error_code(cnp_error error) {
    switch (error) {
        case CNP_OK: return "OK";
        case CNP_NOT_A_STRING: return "NOT_A_STRING";
        case CNP_INVALID_LENGTH: return "INVALID_LENGTH";
        case CNP_NON_DIGIT: return "NON_DIGIT";
        case CNP_INVALID_SEX_DIGIT: return "INVALID_SEX_DIGIT";
        case CNP_NIF_NOT_CNP: return "NIF_NOT_CNP";
        case CNP_INVALID_DATE: return "INVALID_DATE";
        case CNP_FUTURE_DATE: return "FUTURE_DATE";
        case CNP_INVALID_COUNTY: return "INVALID_COUNTY";
        case CNP_COUNTY_NOT_VALID_FOR_DATE: return "COUNTY_NOT_VALID_FOR_DATE";
        case CNP_INVALID_SEQUENCE: return "INVALID_SEQUENCE";
        case CNP_INVALID_CONTROL_DIGIT: return "INVALID_CONTROL_DIGIT";
        case CNP_INVALID_ARGUMENT: return "INVALID_ARGUMENT";
    }
    return "UNKNOWN";
}

const char *cnp_error_message(cnp_error error) {
    switch (error) {
        case CNP_OK: return "The CNP is valid.";
        case CNP_NOT_A_STRING: return "A CNP must be passed as a string.";
        case CNP_INVALID_LENGTH: return "A CNP has exactly 13 digits.";
        case CNP_NON_DIGIT: return "A CNP contains only the digits 0-9 (no spaces or separators).";
        case CNP_INVALID_SEX_DIGIT: return "The first digit (S) must be between 1 and 8.";
        case CNP_NIF_NOT_CNP: return "A first digit of 9 marks a fiscal identification number (NIF) issued by ANAF, not a CNP.";
        case CNP_INVALID_DATE: return "Digits 2-7 (YYMMDD) are not a real calendar date.";
        case CNP_FUTURE_DATE: return "The birth date is in the future.";
        case CNP_INVALID_COUNTY: return "Digits 8-9 (JJ) are not a known county code.";
        case CNP_COUNTY_NOT_VALID_FOR_DATE: return "This county code was no longer in use on the encoded birth date.";
        case CNP_INVALID_SEQUENCE: return "Digits 10-12 (NNN) must be between 001 and 999.";
        case CNP_INVALID_CONTROL_DIGIT: return "The control digit (last digit) does not match.";
        case CNP_INVALID_ARGUMENT: return "An option or the reference date is invalid.";
    }
    return "Unknown error.";
}

/* ---- validation -------------------------------------------------------------------------- */

int cnp_compute_control_digit(const char *first12) {
    static const char key[] = CNP_CONTROL_KEY;
    if (first12 == NULL) return -1;
    int sum = 0;
    for (int i = 0; i < 12; i++) {
        if (first12[i] < '0' || first12[i] > '9') return -1; /* also stops at an early NUL */
        sum += (first12[i] - '0') * (key[i] - '0');
    }
    if (first12[12] != '\0') return -1;
    int remainder = sum % 11;
    return remainder == 10 ? 1 : remainder;
}

static int two_digits(const char *s) {
    return (s[0] - '0') * 10 + (s[1] - '0');
}

/*
 * Resolves the full year for foreign residents (S = 7/8), whose CNP carries no
 * century: the most recent year ending in yy that does not put the birth date
 * after ref.
 */
static int infer_resident_year(int yy, int month, int day, cnp_date ref) {
    int base = ref.year - ref.year % 100;
    int candidates[2] = {base + yy, base - 100 + yy};
    for (int i = 0; i < 2; i++) {
        cnp_date d = {candidates[i], month, day};
        if (is_real_date(d.year, d.month, d.day) && date_key(d) <= date_key(ref)) return d.year;
    }
    /* Not a real date in either century (e.g. 31 February): the date check reports it. */
    return base - 100 + yy;
}

cnp_error cnp_validate(const char *cnp, const cnp_date *reference_date, cnp_info *info) {
    if (cnp == NULL) return CNP_NOT_A_STRING;

    size_t length = 0;
    while (length <= CNP_LENGTH && cnp[length] != '\0') length++; /* never reads past byte 14 */
    if (length != CNP_LENGTH) return CNP_INVALID_LENGTH;
    for (int i = 0; i < CNP_LENGTH; i++) {
        if (cnp[i] < '0' || cnp[i] > '9') return CNP_NON_DIGIT;
    }

    cnp_date ref;
    if (!resolve_reference(reference_date, &ref)) return CNP_INVALID_ARGUMENT;

    char s = cnp[0];
    if (s == '9') return CNP_NIF_NOT_CNP;
    if (s == '0') return CNP_INVALID_SEX_DIGIT;

    bool resident = s == '7' || s == '8';
    cnp_sex sex = (s - '0') % 2 == 1 ? CNP_SEX_MALE : CNP_SEX_FEMALE;
    int yy = two_digits(cnp + 1);
    int month = two_digits(cnp + 3);
    int day = two_digits(cnp + 5);
    int year;
    if (resident) {
        year = infer_resident_year(yy, month, day, ref);
    } else {
        static const int century[7] = {0, 1900, 1900, 1800, 1800, 2000, 2000};
        year = century[s - '0'] + yy;
    }

    if (!is_real_date(year, month, day)) return CNP_INVALID_DATE;
    cnp_date birth = {year, month, day};
    if (date_key(birth) > date_key(ref)) return CNP_FUTURE_DATE;

    char code[3] = {cnp[7], cnp[8], '\0'};
    const cnp_county *county = cnp_get_county(code);
    if (county == NULL) return CNP_INVALID_COUNTY;
    if (!county_valid_for(county, birth)) return CNP_COUNTY_NOT_VALID_FOR_DATE;

    int sequence = (cnp[9] - '0') * 100 + two_digits(cnp + 10);
    if (sequence == 0) return CNP_INVALID_SEQUENCE;

    int control_digit = cnp[12] - '0';
    char first12[13];
    memcpy(first12, cnp, 12);
    first12[12] = '\0';
    if (cnp_compute_control_digit(first12) != control_digit) return CNP_INVALID_CONTROL_DIGIT;

    if (info != NULL) {
        memcpy(info->cnp, cnp, CNP_LENGTH);
        info->cnp[CNP_LENGTH] = '\0';
        info->sex = sex;
        info->birth_date = birth;
        info->age = age_at(birth, ref);
        info->century_inferred = resident;
        info->resident = resident;
        info->county = county;
        info->sequence = sequence;
        info->control_digit = control_digit;
    }
    return CNP_OK;
}

bool cnp_is_valid(const char *cnp, const cnp_date *reference_date) {
    return cnp_validate(cnp, reference_date, NULL) == CNP_OK;
}

/* ---- random ---------------------------------------------------------------------------------- */

void cnp_rng_seed(cnp_rng *rng, uint64_t seed) {
    rng->state = seed;
}

static uint64_t rng_next(cnp_rng *rng) { /* SplitMix64 */
    uint64_t z = (rng->state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

/* Uniform integer in [min, max] (rejection sampling, no modulo bias). */
static long rng_range(cnp_rng *rng, long min, long max) {
    uint64_t span = (uint64_t)(max - min) + 1;
    uint64_t limit = UINT64_MAX - UINT64_MAX % span;
    uint64_t x;
    do {
        x = rng_next(rng);
    } while (x >= limit);
    return min + (long)(x % span);
}

static cnp_rng *default_rng(void) {
    static cnp_rng rng;
    static bool seeded = false;
    if (!seeded) {
        uint64_t seed = (uint64_t)time(NULL) ^ ((uint64_t)clock() << 32) ^ (uint64_t)(uintptr_t)&rng;
        cnp_rng_seed(&rng, seed);
        seeded = true;
    }
    return &rng;
}

/* ---- generation ----------------------------------------------------------------------------------- */

cnp_generate_options cnp_generate_defaults(void) {
    cnp_generate_options o;
    memset(&o, 0, sizeof o);
    o.sex = CNP_SEX_ANY;
    o.min_age = 0;
    o.max_age = 100;
    return o;
}

static cnp_error fail(char *buf, size_t size, const char *format, ...) {
    if (buf != NULL && size > 0) {
        va_list args;
        va_start(args, format);
        vsnprintf(buf, size, format, args);
        va_end(args);
    }
    return CNP_INVALID_ARGUMENT;
}

cnp_error cnp_generate(const cnp_generate_options *options, char out[CNP_LENGTH + 1],
                       char *error_message, size_t error_message_size) {
    char *em = error_message;
    size_t es = error_message_size;
    if (em != NULL && es > 0) em[0] = '\0';

    cnp_generate_options o = options != NULL ? *options : cnp_generate_defaults();
    cnp_rng *rng = o.rng != NULL ? o.rng : default_rng();

    cnp_date ref;
    if (!resolve_reference(o.reference_date, &ref)) {
        return fail(em, es, "reference_date is not a real date");
    }
    if (o.sex != CNP_SEX_ANY && o.sex != CNP_SEX_MALE && o.sex != CNP_SEX_FEMALE) {
        return fail(em, es, "sex must be CNP_SEX_MALE, CNP_SEX_FEMALE or CNP_SEX_ANY");
    }
    cnp_sex sex = o.sex != CNP_SEX_ANY ? o.sex : (rng_range(rng, 0, 1) == 0 ? CNP_SEX_MALE : CNP_SEX_FEMALE);

    if (o.min_age < 0 || o.min_age > 300) {
        return fail(em, es, "min_age must be an integer between 0 and 300, got %d", o.min_age);
    }
    if (o.max_age < o.min_age || o.max_age > 300) {
        return fail(em, es, "max_age must be an integer between %d and 300, got %d", o.min_age, o.max_age);
    }
    if (o.sequence != 0 && (o.sequence < 1 || o.sequence > 999)) {
        return fail(em, es, "sequence must be an integer between 1 and 999, got %d", o.sequence);
    }

    const cnp_county *fixed_county = NULL;
    if (o.county != NULL) {
        fixed_county = cnp_get_county(o.county);
        if (fixed_county == NULL) return fail(em, es, "Unknown county code \"%s\"", o.county);
    }

    cnp_date fixed_date = {0, 0, 0};
    bool has_fixed_date = o.birth_date != NULL;
    if (has_fixed_date) {
        fixed_date = *o.birth_date;
        if (!is_real_date(fixed_date.year, fixed_date.month, fixed_date.day)) {
            return fail(em, es, "birth_date is not a real date");
        }
        if (date_key(fixed_date) > date_key(ref)) return fail(em, es, "birth_date is after reference_date");
    }

    /* Random-date range: age at ref within [min_age, max_age], never before 1800-01-01. */
    long latest = days_from_civil(minus_years(ref, o.min_age));
    long earliest = days_from_civil(minus_years(ref, o.max_age + 1)) + 1;
    cnp_date min_birth = {1800, 1, 1};
    if (earliest < days_from_civil(min_birth)) earliest = days_from_civil(min_birth);
    if (!has_fixed_date && earliest > latest) {
        return fail(em, es, "No birth date in 1800-01-01 or later fits the requested age range");
    }

    /* Some combinations only fit some dates (foreign residents carry no century,
       sectors 47/48 stopped in 1979): random dates are simply drawn again. */
    for (int attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
        cnp_date birth = has_fixed_date ? fixed_date : civil_from_days(rng_range(rng, earliest, latest));
        char iso[11];
        cnp_date_format(birth, iso);

        int s;
        int offset = sex == CNP_SEX_MALE ? 1 : 2;
        if (o.resident) {
            s = 6 + offset;
        } else if (birth.year >= 1800 && birth.year <= 1899) {
            s = 2 + offset;
        } else if (birth.year >= 1900 && birth.year <= 1999) {
            s = offset;
        } else if (birth.year >= 2000 && birth.year <= 2099) {
            s = 4 + offset;
        } else {
            return fail(em, es, "A CNP can only encode birth years 1800-2099, got %d", birth.year);
        }

        if (o.resident) {
            int inferred = infer_resident_year(birth.year % 100, birth.month, birth.day, ref);
            if (inferred != birth.year) {
                if (!has_fixed_date) continue;
                return fail(em, es,
                            "Foreign-resident CNPs (S = 7/8) do not encode the century, so only birth dates from "
                            "the last 100 years can be represented: %s would read back as %04d-%02d-%02d.",
                            iso, inferred, birth.month, birth.day);
            }
        }

        const cnp_county *jj = fixed_county;
        if (jj == NULL) {
            const cnp_county *eligible[64];
            size_t n = 0;
            for (size_t i = 0; i < cnp_internal_county_count && n < 64; i++) {
                const cnp_county *c = &cnp_internal_counties[i];
                if (strcmp(c->code, "70") != 0 && county_valid_for(c, birth)) eligible[n++] = c;
            }
            jj = eligible[rng_range(rng, 0, (long)n - 1)];
        }
        if (!county_valid_for(jj, birth)) {
            if (!has_fixed_date) continue; /* random date too recent for this county: draw another one */
            char until[11];
            cnp_date_format(jj->valid_until, until);
            return fail(em, es, "County code %s (%s) is only valid for births up to %s", jj->code, jj->name, until);
        }

        int nnn = o.sequence != 0 ? o.sequence : (int)rng_range(rng, 1, 999);
        char buf[CNP_LENGTH + 1];
        put_digits(buf, s, 1);
        put_digits(buf + 1, birth.year % 100, 2);
        put_digits(buf + 3, birth.month, 2);
        put_digits(buf + 5, birth.day, 2);
        buf[7] = jj->code[0];
        buf[8] = jj->code[1];
        put_digits(buf + 9, nnn, 3);
        buf[12] = '\0';
        buf[12] = (char)('0' + cnp_compute_control_digit(buf));
        buf[13] = '\0';

        /* Safety net: never hand out a number that our own validator rejects. */
        cnp_info info;
        if (cnp_validate(buf, &ref, &info) != CNP_OK || date_key(info.birth_date) != date_key(birth)) {
            return fail(em, es, "Internal error: generated an invalid CNP (%s). Please report this.", buf);
        }
        memcpy(out, buf, CNP_LENGTH + 1);
        return CNP_OK;
    }
    return fail(em, es, "Could not generate a CNP that fits the requested age range, county and resident status");
}
