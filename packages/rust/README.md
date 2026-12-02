# romanian-cnp-validator (Rust)

Validate, parse and generate Romanian personal numeric codes (CNP). No dependencies, no `unsafe`, Rust 1.70+.

```toml
[dependencies]
romanian-cnp-validator = "1.0"
```

```rust
use romanian_cnp_validator::{self as cnp, Generator, Sex};

assert!(cnp::is_valid("1900101120013"));
assert_eq!(cnp::validate("9900101120011").unwrap_err().code(), "NIF_NOT_CNP");
assert_eq!(cnp::parse("1900101120013").unwrap().county.name, "Cluj");
let generated = Generator::new().sex(Sex::Female).age_range(18, 30).generate().unwrap();
```

The full documentation lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme). It covers how a CNP is built, the control-digit algorithm, edge cases (foreign residents, code 70, NIF numbers) and the official sources behind every rule.

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
