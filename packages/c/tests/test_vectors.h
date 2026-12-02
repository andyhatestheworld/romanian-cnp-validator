/* Shared test vectors (spec/test-vectors.json) for the C and C++ tests. */
#ifndef ROMANIAN_CNP_TEST_VECTORS_H
#define ROMANIAN_CNP_TEST_VECTORS_H

#include "romanian_cnp/cnp.h"

#include <stdbool.h>

struct valid_vector {
    const char *cnp;
    const char *description;
    cnp_sex sex;
    cnp_date birth_date;
    bool century_inferred;
    bool resident;
    const char *county_code;
    int sequence;
};

struct invalid_vector {
    const char *cnp;
    const char *description;
    const char *error;
};

#include "test_vectors.inc"

#define VALID_VECTOR_COUNT (sizeof VALID_VECTORS / sizeof VALID_VECTORS[0])
#define INVALID_VECTOR_COUNT (sizeof INVALID_VECTORS / sizeof INVALID_VECTORS[0])

#endif
