# The algorithm, step by step

This page explains how the library validates, parses and generates a CNP, in
plain pseudocode. It is the same algorithm in every language package: the code
in each package follows these steps in this order, and the shared test vectors
and the cross-language check prove that they agree.

The structure of a CNP (S AA LL ZZ JJ NNN C) and the official sources for each
rule are explained in the README: see [How a CNP works](../README.md#how-a-cnp-works)
and [Edge cases, and where the rules come from](../README.md#edge-cases-and-where-the-rules-come-from).
Numbers in brackets, such as [2], point to the README [References](../README.md#references).

Conventions used below:

- `cnp[i]` is the digit at position `i`, counting from 0. `cnp[1..2]` is the
  number made of positions 1 and 2 (so for `1900101120013`, `cnp[1..2]` is 90).
- Dates are plain calendar dates (year, month, day), with no time zone.
- `ref` is the reference date: "today" for the checks. Every function takes it
  as an option, and uses the current date when it is not given.

## 1. Validate (and parse)

`validate`, `isValid` and `parse` all run the same analysis. It stops at the first
check that fails and returns that error code; `parse` returns the extracted
fields when every check passes.

<!-- check-order:start -->
```text
function analyze(cnp, ref):
    # 1. Shape
    if cnp is not a string:              return NOT_A_STRING
    if length(cnp) != 13:                return INVALID_LENGTH
    if cnp contains anything but 0-9:    return NON_DIGIT

    ref = resolve(ref)                   # today when not given; a bad date is a usage error, not a CNP error

    # 2. S: sex and century
    S = cnp[0]
    if S == 9:                           return NIF_NOT_CNP      # a tax number from ANAF [9]
    if S == 0:                           return INVALID_SEX_DIGIT
    resident = (S == 7 or S == 8)                                # foreign residents [3]-[6]
    sex      = "male" if S is odd else "female"

    # 3. AA LL ZZ: birth date
    yy    = cnp[1..2]
    month = cnp[3..4]
    day   = cnp[5..6]
    if resident:
        year = infer_resident_year(yy, month, day, ref)          # see section 2
    else:
        year = century(S) + yy           # S 1,2 -> 1900; 3,4 -> 1800; 5,6 -> 2000 [2]
    birth = (year, month, day)
    if birth is not a real calendar date: return INVALID_DATE    # leap years included
    if birth > ref:                       return FUTURE_DATE

    # 4. JJ: county
    county = COUNTIES[cnp[7..8]]
    if county does not exist:            return INVALID_COUNTY
    if county.validUntil is set and birth > county.validUntil:
                                         return COUNTY_NOT_VALID_FOR_DATE   # sectors 47, 48 [8]

    # 5. NNN: sequence number
    sequence = cnp[9..11]
    if sequence == 0:                    return INVALID_SEQUENCE

    # 6. C: control digit
    if control_digit(cnp[0..11]) != cnp[12]:
                                         return INVALID_CONTROL_DIGIT

    return valid, with:
        sex, birth date, year, month, day,
        age             = age_at(birth, ref),
        resident,
        centuryInferred = resident,
        county, sequence, controlDigit = cnp[12]
```
<!-- check-order:end -->

### Why this order

- **Cheap shape checks first.** Length and digits come before anything that reads
  the digits, so later steps can rely on 13 digits.
- **The date before the county.** Whether county code 47 or 48 is valid depends on
  the birth date, so the date must be known (and real) first.
- **The control digit last.** A wrong date or county also changes the expected
  control digit. Checking the checksum last means the error names the real problem
  ("not a real date") instead of a symptom ("checksum mismatch").
- **`NIF_NOT_CNP` before `INVALID_SEX_DIGIT`.** Both reject the first digit, but a 9
  is a different kind of number, and saying so is more useful than "invalid".

## 2. Foreign residents: guessing the century

For S = 7 or 8 the CNP carries no century, and no official text says how to read
the year [3]-[6]. The library takes the most recent year that does not put the
birth date after `ref`, and reports `centuryInferred = true` so callers know it
is a guess.

```text
function infer_resident_year(yy, month, day, ref):
    base = ref.year - (ref.year mod 100)        # 2026 -> 2000
    for year in [base + yy, base - 100 + yy]:   # 2000+yy first, then 1900+yy
        if (year, month, day) is a real date and (year, month, day) <= ref:
            return year
    return base - 100 + yy                      # not a real date in either century:
                                                # the date check reports INVALID_DATE
```

Example with `ref = 2026-12-01`: `AA = 25` reads as 2025, and `AA = 30` reads as 1930,
because 2030 is in the future. A resident born in 1925 and one born in 2025
have the same digits, and no software can tell them apart.

## 3. The control digit

```text
CONTROL_KEY = 2 7 9 1 4 6 3 5 8 2 7 9

function control_digit(first12):
    sum = 0
    for i in 0..11:
        sum = sum + first12[i] * CONTROL_KEY[i]
    r = sum mod 11
    return 1 if r == 10 else r
```

The README has a [worked example](../README.md#c-the-control-digit-the-magic-number)
and explains why 11 is used and what the checksum cannot detect.

## 4. Age

```text
function age_at(birth, ref):
    had_birthday = (ref.month, ref.day) >= (birth.month, birth.day)
    return ref.year - birth.year - (0 if had_birthday else 1)
```

Someone born on 29 February has their birthday on 1 March in common years: on
28 February they are still one year younger.

## 5. Generate

`generate` builds a CNP from optional preferences. Every option left out is
chosen at random. It never returns a CNP that its own validator would reject.

```text
function generate(options):
    ref      = resolve(options.referenceDate)
    resident = options.resident or false
    sex      = options.sex or random("male", "female")
    minAge   = options.minAge or 0            # integer, 0..300
    maxAge   = options.maxAge or 100          # integer, minAge..300
    county   = options.county                 # unknown code -> error
    sequence = options.sequence               # integer, 1..999
    if options.birthDate is given:
        fixed = options.birthDate
        if fixed > ref: error "birthDate is after referenceDate"

    repeat at most 1000 times:
        birth = fixed or random_birth_date(ref, minAge, maxAge)
        S     = sex_digit(sex, birth.year, resident)   # error if the year is outside 1800-2099

        if resident and infer_resident_year(birth.year mod 100, birth.month, birth.day, ref) != birth.year:
            if fixed: error "would read back as <the year the validator would infer>"
            else:     try again                         # draw another date

        jj = county or random county where code != 70 and (no validUntil or birth <= validUntil)
        if jj.validUntil is set and birth > jj.validUntil:
            if fixed: error "county is only valid for births up to <validUntil>"
            else:     try again

        nnn    = sequence or random integer 1..999
        first12 = S + 2 digits(birth.year mod 100) + 2 digits(birth.month)
                    + 2 digits(birth.day) + jj.code + 3 digits(nnn)
        cnp    = first12 + control_digit(first12)

        # safety net
        if parse(cnp, ref) fails or its birth date != birth:
            error "internal error, please report"
        return cnp

    error "no CNP fits the requested age range, county and resident status"
```

```text
function random_birth_date(ref, minAge, maxAge):
    latest   = ref minus minAge years               # 29 Feb falls back to 28 Feb
    earliest = the day after (ref minus (maxAge + 1) years)
    earliest = max(earliest, 1800-01-01)            # the oldest date a CNP can encode
    if earliest > latest: error "no birth date fits the age range"
    return a uniformly random day between earliest and latest

function sex_digit(sex, year, resident):
    offset = 1 if sex == "male" else 2
    if resident:         return 6 + offset          # 7 or 8
    if year in 1800..1899: return 2 + offset        # 3 or 4
    if year in 1900..1999: return offset            # 1 or 2
    if year in 2000..2099: return 4 + offset        # 5 or 6
    error "a CNP can only encode birth years 1800-2099"
```

Notes on the choices:

- **Code 70 is never chosen at random.** It is valid, but a random county looks more
  like real test data. Pass `county: "70"` to get it.
- **Random dates are redrawn, explicit dates are refused.** When a random date
  cannot work (a sector abolished before that date, a resident date that would
  read back in the wrong century), the generator simply draws again. An explicit
  `birthDate` that cannot work is an error with a message, because silently
  changing what the caller asked for would hide a mistake.
- **Seeds.** Every package lets you pass your own random source, so tests can be
  repeated. The same seed gives the same result within one language, but not
  across languages, because each language has its own random number generator.

## Keeping this page in step with the code

The order of the error codes inside the `analyze` block above is checked by
`python .claude/skills/fix-across-languages/scripts/check_parity.py`. If you
change the order of the checks, update this page in the same commit.
