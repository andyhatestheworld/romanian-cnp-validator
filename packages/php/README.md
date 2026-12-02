# romanian-cnp-validator (PHP)

Validate, parse and generate Romanian personal numeric codes (CNP). PHP 8.3+, zero dependencies, strict types.

```bash
composer require andyhatestheworld/romanian-cnp-validator
```

Packagist reads the package from the repository root (`composer.json` there), so this folder
holds only the source, the tests and their configuration.

```php
use RomanianCnpValidator\Cnp;

Cnp::isValid('1900101120013');                          // true
Cnp::validate('9900101120011')->error->value;           // 'NIF_NOT_CNP'
Cnp::parse('2851231431232')->county->name;              // 'București, Sectorul 3'
Cnp::generate(sex: 'female', minAge: 18, maxAge: 30);   // an adult woman under 31
```

The full documentation lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme). It covers how a CNP is built, the control-digit algorithm, edge cases (foreign residents, code 70, NIF numbers) and the official sources behind every rule.

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
