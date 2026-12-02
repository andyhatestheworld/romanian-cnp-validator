"""Independent re-implementation of the rules, written straight from the README,
without looking at the packages. Compares its verdicts with the packages' output.

It deliberately does not read spec/counties.json: if all the packages picked up
the same mistake from the spec, this file would still disagree. When a rule
really changes, update it here too.

Usage: python oracle.py corpus.txt package_output.txt YYYY-MM-DD
"""
import calendar
import datetime as dt
import sys

COUNTIES = {f"{n:02d}" for n in range(1, 47)} | {"47", "48", "51", "52", "70"}
SECTOR_END = dt.date(1979, 8, 3)


def verdict(c, ref):
    if len(c) != 13:
        return "INVALID_LENGTH", None
    if not all(ch in "0123456789" for ch in c):
        return "NON_DIGIT", None
    s = int(c[0])
    if s == 9:
        return "NIF_NOT_CNP", None
    if s == 0:
        return "INVALID_SEX_DIGIT", None
    yy, mm, dd = int(c[1:3]), int(c[3:5]), int(c[5:7])

    def real(y):
        return 1 <= mm <= 12 and 1 <= dd <= calendar.monthrange(y, mm)[1]

    if s in (7, 8):
        year = None
        for y in (ref.year // 100 * 100 + yy, ref.year // 100 * 100 - 100 + yy):
            if real(y) and dt.date(y, mm, dd) <= ref:
                year = y
                break
        if year is None:
            year = ref.year // 100 * 100 - 100 + yy
    else:
        year = {1: 1900, 2: 1900, 3: 1800, 4: 1800, 5: 2000, 6: 2000}[s] + yy
    if not real(year):
        return "INVALID_DATE", None
    birth = dt.date(year, mm, dd)
    if birth > ref:
        return "FUTURE_DATE", None
    jj = c[7:9]
    if jj not in COUNTIES:
        return "INVALID_COUNTY", None
    if jj in ("47", "48") and birth > SECTOR_END:
        return "COUNTY_NOT_VALID_FOR_DATE", None
    if c[9:12] == "000":
        return "INVALID_SEQUENCE", None
    r = sum(int(a) * int(b) for a, b in zip(c[:12], "279146358279")) % 11
    if int(c[12]) != (1 if r == 10 else r):
        return "INVALID_CONTROL_DIGIT", None
    age = ref.year - year - ((ref.month, ref.day) < (mm, dd))
    sex = "male" if s % 2 else "female"
    res = int(s in (7, 8))
    return "OK", f"{sex}|{birth.isoformat()}|{age}|{res}|{res}|{jj}|{int(c[9:12])}|{c[12]}"


corpus = open(sys.argv[1], encoding="utf-8").read().split("\n")[:-1]
package = open(sys.argv[2], encoding="utf-8").read().split("\n")[:-1]
ref = dt.date.fromisoformat(sys.argv[3])
assert len(corpus) == len(package)
mismatches = 0
for c, line in zip(corpus, package):
    code, rest = verdict(c, ref)
    expected = f"{c}|{code}" + (f"|{rest}" if rest else "")
    if expected != line:
        mismatches += 1
        if mismatches <= 5:
            print("  oracle:", expected, "\n  package:", line)
print(f"  oracle vs packages ({ref}): {len(corpus)} inputs, {mismatches} mismatches")
sys.exit(1 if mismatches else 0)
