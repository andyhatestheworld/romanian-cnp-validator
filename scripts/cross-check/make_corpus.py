"""Builds the input corpus for the cross-language check (see run.sh).

About 60,000 CNP-like inputs: every S and JJ value, every month/day edge,
the 1979 sector boundary, residents around the reference dates, random valid
numbers and their one-digit / swapped-digit mutations, random strings and
malformed input. Deterministic (fixed seed), and independent of the packages
on purpose: the control digit is computed here.

    python make_corpus.py OUTPUT_FILE
"""
import random
import sys

rng = random.Random(20261201)
W = "279146358279"


def cd(first12):
    r = sum(int(a) * int(b) for a, b in zip(first12, W)) % 11
    return "1" if r == 10 else str(r)


def make(s, yy, mm, dd, jj, nnn):
    b = f"{s}{yy:02d}{mm:02d}{dd:02d}{jj:02d}{nnn:03d}"
    return b + cd(b)


out = set()

# 1. Exhaustive-ish structure: every S, every JJ 00-99, special sequences
for s in range(10):
    for jj in range(100):
        for nnn in (0, 1, 500, 999):
            out.add(make(s, rng.randrange(100), rng.randrange(1, 13), rng.randrange(1, 29), jj, nnn))

# 2. Every day of the calendar (incl. invalid days 0, 29-32, months 0 and 13) for each S
for s in range(1, 10):
    for yy in (0, 1, 4, 24, 25, 26, 27, 28, 50, 79, 96, 99):
        for mm in range(0, 14):
            for dd in (0, 1, 28, 29, 30, 31, 32):
                out.add(make(s, yy, mm, dd, rng.choice([12, 40, 47, 48, 70, 52]), rng.randrange(1, 1000)))

# 3. Sectors 47/48 around 1979-08-03/04, residents around the reference dates
for s in (1, 2, 7, 8):
    for (yy, mm, dd) in [(79, 8, 2), (79, 8, 3), (79, 8, 4), (79, 12, 31), (80, 1, 1), (78, 1, 1)]:
        for jj in (46, 47, 48):
            out.add(make(s, yy, mm, dd, jj, 1))
for s in (7, 8):
    for yy in (0, 25, 26, 27):
        for mm, dd in [(1, 1), (2, 28), (2, 29), (11, 30), (12, 1), (12, 2), (12, 31)]:
            out.add(make(s, yy, mm, dd, 40, 1))

# 4. Random fully valid-looking numbers, plus single-digit and swap mutations
base = []
for _ in range(15000):
    c = make(rng.randrange(1, 9), rng.randrange(100), rng.randrange(1, 13), rng.randrange(1, 29),
             rng.choice(list(range(1, 53)) + [70]), rng.randrange(1, 1000))
    base.append(c)
    out.add(c)
for c in base[:8000]:
    i = rng.randrange(13)
    out.add(c[:i] + str((int(c[i]) + rng.randrange(1, 10)) % 10) + c[i + 1:])
    j = rng.randrange(12)
    out.add(c[:j] + c[j + 1] + c[j] + c[j + 2:])

# 5. Completely random 13-digit strings
for _ in range(15000):
    out.add("".join(rng.choice("0123456789") for _ in range(13)))

# 6. Malformed: wrong lengths, letters, empty
for n in range(0, 16):
    out.add("1" * n)
    out.add("".join(rng.choice("0123456789") for _ in range(n)))
for c in base[:300]:
    i = rng.randrange(13)
    out.add(c[:i] + rng.choice("AxZ-+.") + c[i + 1:])
    out.add(c[:12])
    out.add(c + "0")

lines = sorted(out)
with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
print(len(lines), "inputs")
