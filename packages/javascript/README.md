# romanian-cnp-validator

Validate, parse and generate Romanian personal numeric codes (CNP), with zero dependencies and TypeScript types.

```bash
npm install romanian-cnp-validator
```

```ts
import { isValid, validate, parse, generate } from 'romanian-cnp-validator';

isValid('1900101120013');                       // true
validate('9900101120011').error;                // 'NIF_NOT_CNP'
parse('1900101120013')?.county.name;            // 'Cluj'
generate({ sex: 'female', minAge: 18, maxAge: 30 });
```

Or straight from a CDN, which exposes `window.RomanianCNP`:

```html
<script src="https://cdn.jsdelivr.net/npm/romanian-cnp-validator@1/dist/cnp.min.js"></script>
```

The full documentation covers how a CNP is built, the control-digit algorithm, edge cases such as foreign residents, code 70 and NIF numbers, and the official sources behind every rule. It lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme).

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
