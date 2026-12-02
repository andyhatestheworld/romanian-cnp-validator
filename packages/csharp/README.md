# RomanianCnpValidator (.NET)

Validate, parse and generate Romanian personal numeric codes (CNP). Zero dependencies. Targets .NET Standard 2.0 and .NET 8, so it runs on .NET Framework 4.6.1+, .NET 5 to 10, Unity and Xamarin. Trimming- and AOT-friendly.

```bash
dotnet add package RomanianCnpValidator
```

```csharp
using RomanianCnpValidator;

Cnp.IsValid("1900101120013");                      // true
Cnp.Validate("9900101120011").Error;               // CnpError.NifNotCnp (ToCode() is "NIF_NOT_CNP")
Cnp.Parse("1900101120013")!.County.Name;           // "Cluj"
Cnp.Generate(new GenerateOptions { Sex = Sex.Female, MinAge = 18, MaxAge = 30 });
```

The full documentation lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme). It covers how a CNP is built, the control-digit algorithm, edge cases (foreign residents, code 70, NIF numbers) and the official sources behind every rule.

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
