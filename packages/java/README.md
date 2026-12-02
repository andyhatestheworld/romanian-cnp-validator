# romanian-cnp-validator (Java / Kotlin)

Validate, parse and generate Romanian personal numeric codes (CNP). Java 17+, zero dependencies, works from Kotlin as-is.

```xml
<dependency>
  <groupId>io.github.andyhatestheworld</groupId>
  <artifactId>romanian-cnp-validator</artifactId>
  <version>1.0.0</version>
</dependency>
```

```kotlin
implementation("io.github.andyhatestheworld:romanian-cnp-validator:1.0.0")
```

```java
import io.github.andyhatestheworld.cnp.Cnp;

Cnp.isValid("1900101120013");                         // true
Cnp.validate("9900101120011").error();                // CnpError.NIF_NOT_CNP
Cnp.parse("1900101120013").orElseThrow().county();    // County[code=12, name=Cluj, ...]
Cnp.generate(GenerateOptions.builder().sex(Sex.FEMALE).minAge(18).maxAge(30).build());
```

The full documentation lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme). It covers how a CNP is built, the control-digit algorithm, edge cases (foreign residents, code 70, NIF numbers) and the official sources behind every rule.

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
