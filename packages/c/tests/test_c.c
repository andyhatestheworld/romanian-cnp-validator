/*
 * Pure C11 tests: the shared test vectors through the C API, plus the parts
 * of the C API the C++ wrapper hides (NULL handling, buffers, error codes).
 */
#include "romanian_cnp/cnp.h"
#include "test_vectors.h"

#include <stdio.h>
#include <string.h>

static int tests_run = 0;
static int tests_failed = 0;

#define CHECK(name, expr)                                                    \
    do {                                                                     \
        tests_run++;                                                         \
        if (!(expr)) {                                                       \
            tests_failed++;                                                  \
            printf("FAIL  %s\n      %s:%d: %s\n", name, __FILE__, __LINE__, #expr); \
        }                                                                    \
    } while (0)

static bool same_date(cnp_date a, cnp_date b) {
    return a.year == b.year && a.month == b.month && a.day == b.day;
}

int main(void) {
    const cnp_date ref = VECTORS_REFERENCE_DATE;

    for (size_t i = 0; i < VALID_VECTOR_COUNT; i++) {
        const struct valid_vector *v = &VALID_VECTORS[i];
        cnp_info info;
        bool ok = cnp_validate(v->cnp, &ref, &info) == CNP_OK && cnp_is_valid(v->cnp, &ref) &&
                  info.sex == v->sex && same_date(info.birth_date, v->birth_date) &&
                  info.century_inferred == v->century_inferred && info.resident == v->resident &&
                  strcmp(info.county->code, v->county_code) == 0 && info.sequence == v->sequence &&
                  strcmp(info.cnp, v->cnp) == 0;
        CHECK(v->description, ok);
    }
    for (size_t i = 0; i < INVALID_VECTOR_COUNT; i++) {
        const struct invalid_vector *v = &INVALID_VECTORS[i];
        cnp_error e = cnp_validate(v->cnp, &ref, NULL);
        CHECK(v->description, strcmp(cnp_error_code(e), v->error) == 0 && !cnp_is_valid(v->cnp, &ref));
    }

    /* C-only behaviour */
    CHECK("NULL CNP", cnp_validate(NULL, &ref, NULL) == CNP_NOT_A_STRING);
    CHECK("info may be NULL", cnp_validate("1900101120013", &ref, NULL) == CNP_OK);
    CHECK("NULL reference date means today", cnp_is_valid("1900101120013", NULL));
    cnp_date bad = {2026, 2, 30};
    CHECK("bad reference date", cnp_validate("1900101120013", &bad, NULL) == CNP_INVALID_ARGUMENT);
    CHECK("long input is not read past 14 bytes", cnp_validate("19001011200130000000", &ref, NULL) == CNP_INVALID_LENGTH);
    CHECK("every error has a code", strcmp(cnp_error_code(CNP_COUNTY_NOT_VALID_FOR_DATE), "COUNTY_NOT_VALID_FOR_DATE") == 0);
    CHECK("every error has a message", strstr(cnp_error_message(CNP_NIF_NOT_CNP), "ANAF") != NULL);

    size_t count = 0;
    const cnp_county *all = cnp_counties(&count);
    CHECK("county count", count == 51 && strcmp(all[0].name, "Alba") == 0);
    CHECK("county lookup", cnp_get_county("12") != NULL && strcmp(cnp_get_county("12")->name, "Cluj") == 0);
    CHECK("unknown county", cnp_get_county("99") == NULL && cnp_get_county(NULL) == NULL);

    cnp_date parsed;
    char iso[11];
    CHECK("date parse", cnp_date_parse("2000-02-29", &parsed) && same_date(parsed, (cnp_date){2000, 2, 29}));
    CHECK("date parse rejects 1900-02-29", !cnp_date_parse("1900-02-29", &parsed));
    cnp_date_format((cnp_date){1979, 8, 3}, iso);
    CHECK("date format", strcmp(iso, "1979-08-03") == 0);

    cnp_rng rng;
    cnp_rng_seed(&rng, 42);
    cnp_generate_options o = cnp_generate_defaults();
    o.reference_date = &ref;
    o.rng = &rng;
    char out[CNP_LENGTH + 1];
    bool all_valid = true;
    for (int i = 0; i < 1000; i++) {
        all_valid = all_valid && cnp_generate(&o, out, NULL, 0) == CNP_OK && cnp_is_valid(out, &ref);
    }
    CHECK("generate (C API)", all_valid);

    char message[200];
    o.county = "99";
    CHECK("generate error message",
          cnp_generate(&o, out, message, sizeof message) == CNP_INVALID_ARGUMENT && strstr(message, "99") != NULL);
    CHECK("generate with NULL options", cnp_generate(NULL, out, NULL, 0) == CNP_OK && cnp_is_valid(out, NULL));

    if (tests_failed == 0) {
        printf("PASS: all %d tests passed.\n", tests_run);
        return 0;
    }
    printf("FAIL: %d of %d tests failed.\n", tests_failed, tests_run);
    return 1;
}
