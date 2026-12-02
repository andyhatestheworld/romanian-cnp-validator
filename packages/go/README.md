# romanian-cnp-validator (Go)

Validate, parse and generate Romanian personal numeric codes (CNP). Go 1.26+, standard library only.

```bash
go get github.com/andyhatestheworld/romanian-cnp-validator/packages/go
```

```go
import cnp "github.com/andyhatestheworld/romanian-cnp-validator/packages/go"

cnp.IsValid("1900101120013")                          // true
cnp.ErrorCode(cnp.Validate("9900101120011"))          // cnp.NifNotCnp ("NIF_NOT_CNP")
info, _ := cnp.Parse("1900101120013")                 // info.County.Name == "Cluj"
c, err := cnp.Generate(cnp.WithSex(cnp.Female), cnp.WithAgeRange(18, 30))
```

The full documentation lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme). It covers how a CNP is built, the control-digit algorithm, edge cases (foreign residents, code 70, NIF numbers) and the official sources behind every rule.

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
