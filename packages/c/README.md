# romanian-cnp-validator (C / C++)

Validate, parse and generate Romanian personal numeric codes (CNP). The core is written in C11, with no heap allocation and no dependencies, and can be called from C, C++ and any language with a C FFI. A C++17 header (`cnp.hpp`) adds a modern API on top: `std::string_view`, `std::optional`, `enum class` and exceptions.

```cmake
include(FetchContent)
FetchContent_Declare(romanian_cnp
    GIT_REPOSITORY https://github.com/andyhatestheworld/romanian-cnp-validator.git
    GIT_TAG v1.0.0
    SOURCE_SUBDIR packages/c)
FetchContent_MakeAvailable(romanian_cnp)
target_link_libraries(your_app PRIVATE romanian_cnp::romanian_cnp)
```

```cpp
#include <romanian_cnp/cnp.hpp>
namespace cnp = romanian_cnp;

cnp::is_valid("1900101120013");               // true
cnp::validate("9900101120011").error;         // cnp::Error::NifNotCnp
cnp::parse("1900101120013")->county.name;     // "Cluj"
```

```c
#include <romanian_cnp/cnp.h>

cnp_info info;
if (cnp_validate("1900101120013", NULL, &info) == CNP_OK) { /* info.birth_date, info.county->name, ... */ }
```

The full documentation lives in the [main README](https://github.com/andyhatestheworld/romanian-cnp-validator#readme). It covers how a CNP is built, the control-digit algorithm, edge cases (foreign residents, code 70, NIF numbers) and the official sources behind every rule.

MIT License, Copyright (c) 2026 Andrei-Florin Opriș
