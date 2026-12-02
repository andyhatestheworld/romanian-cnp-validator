# romanian-cnp-validator

Validate, parse and generate Romanian personal numeric codes (CNP). Zero dependencies, fully typed, Python 3.11+.

```bash
pip install romanian-cnp-validator
```

```python
from romanian_cnp_validator import is_valid, validate, parse, generate

is_valid("1900101120013")                  # True
validate("9900101120011").error            # CnpError.NIF_NOT_CNP
parse("1900101120013").county.name         # 'Cluj'
generate(sex="female", min_age=18, max_age=30)
```

The full documentation lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme). It covers how a CNP is built, the control-digit algorithm, edge cases (foreign residents, code 70, NIF numbers) and the official sources behind every rule.

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
