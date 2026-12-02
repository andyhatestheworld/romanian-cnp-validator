"""Cross-check runner for the Python package. See run.sh.

    python run_py.py validate CORPUS_FILE YYYY-MM-DD
    python run_py.py generate COUNT YYYY-MM-DD
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "packages" / "python" / "src"))
from romanian_cnp_validator import COUNTIES, generate, parse, validate  # noqa: E402

mode, arg, ref = sys.argv[1], sys.argv[2], sys.argv[3]
lines = []
if mode == "validate":
    with open(arg, encoding="utf-8", newline="") as f:
        data = f.read().split("\n")[:-1]
    for c in data:
        r = validate(c, reference_date=ref)
        if not r.valid:
            lines.append(f"{c}|{r.error.value}")
            continue
        i = parse(c, reference_date=ref)
        lines.append(f"{c}|OK|{i.sex}|{i.birth_date.isoformat()}|{i.age}|{int(i.century_inferred)}|"
                     f"{int(i.resident)}|{i.county.code}|{i.sequence}|{i.control_digit}")
else:
    rng = random.Random(1)
    codes = [c.code for c in COUNTIES]
    for k in range(int(arg)):
        opts = dict(reference_date=ref, rng=rng, resident=k % 3 == 0, sex=["male", "female"][k % 2],
                    min_age=k % 40, max_age=k % 40 + 5 + k % 90)
        if k % 5 == 0:
            opts["county"] = codes[k % len(codes)]
        try:
            lines.append(generate(**opts))
        except ValueError:
            pass  # a combination that cannot exist (e.g. sector 47 for a 20-year-old)
sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
