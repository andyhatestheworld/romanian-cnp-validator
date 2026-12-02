/*
 * romanian-cnp-validator: validate, parse and generate Romanian personal
 * numeric codes (CNP).
 *
 * C11 API. No heap allocation, no global state except the default random
 * generator used by cnp_generate() when you do not pass your own.
 * For C++ there is a modern wrapper in <romanian_cnp/cnp.hpp>.
 *
 * MIT License, Copyright (c) 2026 Andrei-Florin Opriș
 * https://github.com/andyhatestheworld/romanian-cnp-validator
 */
#ifndef ROMANIAN_CNP_H
#define ROMANIAN_CNP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Number of digits in a CNP. Buffers holding one need CNP_LENGTH + 1 bytes. */
#define CNP_LENGTH 13

/** The "magic number": weights applied to the first 12 digits. */
#define CNP_CONTROL_KEY "279146358279"

/**
 * Result of every function that can fail. The checks in cnp_validate() run in
 * this order. cnp_error_code() returns the same string used by every
 * language package (e.g. "INVALID_DATE").
 */
typedef enum cnp_error {
    CNP_OK = 0,
    CNP_NOT_A_STRING,              /* the CNP pointer is NULL */
    CNP_INVALID_LENGTH,
    CNP_NON_DIGIT,
    CNP_INVALID_SEX_DIGIT,
    CNP_NIF_NOT_CNP,
    CNP_INVALID_DATE,
    CNP_FUTURE_DATE,
    CNP_INVALID_COUNTY,
    CNP_COUNTY_NOT_VALID_FOR_DATE,
    CNP_INVALID_SEQUENCE,
    CNP_INVALID_CONTROL_DIGIT,
    /* Not a CNP problem: the options or the reference date are invalid.
       The other languages throw an exception in this case. */
    CNP_INVALID_ARGUMENT
} cnp_error;

/** A plain calendar date. year == 0 means "no date". */
typedef struct cnp_date {
    int year;
    int month; /* 1-12 */
    int day;   /* 1-31 */
} cnp_date;

typedef enum cnp_sex {
    CNP_SEX_ANY = 0, /* only meaningful in cnp_generate_options */
    CNP_SEX_MALE = 1,
    CNP_SEX_FEMALE = 2
} cnp_sex;

typedef enum cnp_county_type {
    CNP_COUNTY_TYPE_COUNTY,
    CNP_COUNTY_TYPE_MUNICIPALITY,
    CNP_COUNTY_TYPE_SECTOR,
    CNP_COUNTY_TYPE_NATIONAL
} cnp_county_type;

/** One entry of the JJ (county) table. All strings are static, UTF-8. */
typedef struct cnp_county {
    const char *code;      /* "01" ... "52", "70" */
    const char *name;      /* Romanian name with diacritics, UTF-8 */
    const char *iso3166_2; /* e.g. "RO-CJ", or NULL for the national code 70 */
    cnp_county_type type;
    cnp_date valid_until;  /* last birth date for which the code can appear; year 0 = open-ended */
} cnp_county;

/** Everything a valid CNP encodes. */
typedef struct cnp_info {
    char cnp[CNP_LENGTH + 1];
    cnp_sex sex;
    cnp_date birth_date;
    int age;               /* full years at the reference date */
    bool century_inferred; /* true for foreign residents (S = 7/8) */
    bool resident;         /* true when S is 7 or 8 */
    const cnp_county *county;
    int sequence;          /* NNN, 1 to 999 */
    int control_digit;     /* C, 0 to 9 */
} cnp_info;

/* ---- validation ------------------------------------------------------------ */

/**
 * Validates a NUL-terminated CNP. On success fills *info (if not NULL).
 * reference_date is the "today" used to reject future birth dates, compute
 * ages and infer the century of foreign residents; NULL means today.
 * Returns CNP_INVALID_ARGUMENT if reference_date is not a real date.
 */
cnp_error cnp_validate(const char *cnp, const cnp_date *reference_date, cnp_info *info);

/** True when cnp is a valid CNP. A bad reference_date makes it return false. */
bool cnp_is_valid(const char *cnp, const cnp_date *reference_date);

/** Machine-readable code, e.g. "INVALID_CONTROL_DIGIT" ("OK" for CNP_OK). */
const char *cnp_error_code(cnp_error error);

/** Human-readable explanation. */
const char *cnp_error_message(cnp_error error);

/**
 * Control digit (C) for the first 12 digits: multiply each digit by its weight
 * in 279146358279, add everything up, take the remainder of the division by 11;
 * a remainder of 10 becomes 1. Returns -1 unless first12 is exactly 12 digits.
 */
int cnp_compute_control_digit(const char *first12);

/* ---- counties ------------------------------------------------------------------ */

/** Looks up a JJ code ("01" to "52", "70"). Returns NULL for unknown codes. */
const cnp_county *cnp_get_county(const char *code);

/** The full JJ table: *count receives the number of entries. */
const cnp_county *cnp_counties(size_t *count);

/* ---- dates ----------------------------------------------------------------------- */

/** Parses a strict "YYYY-MM-DD" string into a real calendar date. */
bool cnp_date_parse(const char *text, cnp_date *out);

/** Formats as "YYYY-MM-DD" into buf (at least 11 bytes). */
void cnp_date_format(cnp_date date, char buf[11]);

/** Today's date in local time. */
cnp_date cnp_today(void);

/* ---- generation ------------------------------------------------------------------- */

/** Small seedable random generator (SplitMix64). Not cryptographic. */
typedef struct cnp_rng {
    uint64_t state;
} cnp_rng;

void cnp_rng_seed(cnp_rng *rng, uint64_t seed);

typedef struct cnp_generate_options {
    cnp_sex sex;                 /* CNP_SEX_ANY = random */
    const cnp_date *birth_date;  /* exact date, overrides min_age/max_age; NULL = random */
    int min_age;                 /* full years at reference_date, default 0 */
    int max_age;                 /* default 100 */
    const char *county;          /* two-digit JJ code; NULL = random code valid for the date (never "70") */
    bool resident;               /* foreign resident (S = 7/8) */
    int sequence;                /* NNN 1-999; 0 = random */
    const cnp_date *reference_date; /* NULL = today */
    cnp_rng *rng;                /* NULL = an internal generator seeded from the clock (not thread-safe) */
} cnp_generate_options;

/** Options with the defaults: everything random, ages 0 to 100. */
cnp_generate_options cnp_generate_defaults(void);

/**
 * Builds a valid CNP from preferences into out (CNP_LENGTH + 1 bytes).
 * Returns CNP_OK, or CNP_INVALID_ARGUMENT with an explanation written to
 * error_message (if not NULL) when the options are invalid or contradictory.
 *
 * Generated numbers are structurally valid and may belong to a real person:
 * use them for tests and mock data only.
 */
cnp_error cnp_generate(const cnp_generate_options *options, char out[CNP_LENGTH + 1],
                       char *error_message, size_t error_message_size);

#ifdef __cplusplus
}
#endif

#endif /* ROMANIAN_CNP_H */
