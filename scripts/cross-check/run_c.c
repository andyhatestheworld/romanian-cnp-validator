/* Cross-check runner for the C package; built by packages/c/CMakeLists.txt as cnp_cross_check. See run.sh. */
#include "romanian_cnp/cnp.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc < 4) return 2;
    cnp_date ref;
    if (!cnp_date_parse(argv[3], &ref)) return 2;

    if (strcmp(argv[1], "validate") == 0) {
        FILE *f = fopen(argv[2], "rb");
        if (!f) return 2;
        char line[256];
        while (fgets(line, sizeof line, f)) {
            size_t n = strlen(line);
            if (n && line[n - 1] == '\n') line[--n] = '\0';
            cnp_info i;
            cnp_error e = cnp_validate(line, &ref, &i);
            if (e != CNP_OK) {
                printf("%s|%s\n", line, cnp_error_code(e));
                continue;
            }
            char iso[11];
            cnp_date_format(i.birth_date, iso);
            printf("%s|OK|%s|%s|%d|%d|%d|%s|%d|%d\n", line, i.sex == CNP_SEX_MALE ? "male" : "female", iso, i.age,
                   (int)i.century_inferred, (int)i.resident, i.county->code, i.sequence, i.control_digit);
        }
        fclose(f);
        return 0;
    }

    size_t count = 0;
    const cnp_county *all = cnp_counties(&count);
    cnp_rng rng;
    cnp_rng_seed(&rng, 4);
    long total = atol(argv[2]);
    for (long k = 0; k < total; k++) {
        cnp_generate_options o = cnp_generate_defaults();
        o.reference_date = &ref;
        o.rng = &rng;
        o.resident = k % 3 == 0;
        o.sex = k % 2 ? CNP_SEX_FEMALE : CNP_SEX_MALE;
        o.min_age = (int)(k % 40);
        o.max_age = (int)(k % 40 + 5 + k % 90);
        if (k % 5 == 0) o.county = all[k % (long)count].code;
        char out[CNP_LENGTH + 1];
        if (cnp_generate(&o, out, NULL, 0) == CNP_OK) printf("%s\n", out);
    }
    return 0;
}
