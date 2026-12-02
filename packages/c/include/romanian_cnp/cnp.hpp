// romanian-cnp-validator: C++17 API on top of the C library (cnp.h).
//
//   #include <romanian_cnp/cnp.hpp>
//   namespace cnp = romanian_cnp;
//
//   cnp::is_valid("1900101120013");                 // true
//   cnp::validate("9900101120011").error;           // cnp::Error::NifNotCnp
//   cnp::parse("1900101120013")->county.name;       // "Cluj"
//   cnp::generate({.sex = cnp::Sex::Female});       // C++20 designated initializers, or set fields
//
// MIT License, Copyright (c) 2026 Andrei-Florin Opriș
#ifndef ROMANIAN_CNP_HPP
#define ROMANIAN_CNP_HPP

#include "cnp.h"

#include <cstdint>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace romanian_cnp {

/** Reason a CNP was rejected. The checks run in this order. */
enum class Error {
    NotAString = CNP_NOT_A_STRING,
    InvalidLength = CNP_INVALID_LENGTH,
    NonDigit = CNP_NON_DIGIT,
    InvalidSexDigit = CNP_INVALID_SEX_DIGIT,
    NifNotCnp = CNP_NIF_NOT_CNP,
    InvalidDate = CNP_INVALID_DATE,
    FutureDate = CNP_FUTURE_DATE,
    InvalidCounty = CNP_INVALID_COUNTY,
    CountyNotValidForDate = CNP_COUNTY_NOT_VALID_FOR_DATE,
    InvalidSequence = CNP_INVALID_SEQUENCE,
    InvalidControlDigit = CNP_INVALID_CONTROL_DIGIT,
};

/** The code shared by every language package, e.g. "INVALID_DATE". */
inline std::string_view error_code(Error e) { return cnp_error_code(static_cast<cnp_error>(e)); }

/** Human-readable explanation. */
inline std::string_view error_message(Error e) { return cnp_error_message(static_cast<cnp_error>(e)); }

enum class Sex { Male = CNP_SEX_MALE, Female = CNP_SEX_FEMALE };

inline std::string_view to_string(Sex s) { return s == Sex::Male ? "male" : "female"; }

enum class CountyType {
    County = CNP_COUNTY_TYPE_COUNTY,
    Municipality = CNP_COUNTY_TYPE_MUNICIPALITY,
    Sector = CNP_COUNTY_TYPE_SECTOR,
    National = CNP_COUNTY_TYPE_NATIONAL,
};

inline std::string_view to_string(CountyType t) {
    switch (t) {
        case CountyType::County: return "county";
        case CountyType::Municipality: return "municipality";
        case CountyType::Sector: return "sector";
        case CountyType::National: return "national";
    }
    return "unknown";
}

/** A plain calendar date. */
struct Date {
    int year = 0;
    int month = 0;
    int day = 0;

    /** Parses a strict "YYYY-MM-DD"; throws std::invalid_argument if it is not a real date. */
    static Date parse(std::string_view text) {
        std::string s(text);
        cnp_date d;
        if (!cnp_date_parse(s.c_str(), &d)) {
            throw std::invalid_argument("date must be a real date in YYYY-MM-DD format, got \"" + s + "\"");
        }
        return {d.year, d.month, d.day};
    }

    static Date today() {
        cnp_date d = cnp_today();
        return {d.year, d.month, d.day};
    }

    /** "YYYY-MM-DD" */
    std::string iso() const {
        char buf[11];
        cnp_date_format(to_c(), buf);
        return buf;
    }

    cnp_date to_c() const { return cnp_date{year, month, day}; }

    friend bool operator==(const Date &a, const Date &b) {
        return a.year == b.year && a.month == b.month && a.day == b.day;
    }
    friend bool operator!=(const Date &a, const Date &b) { return !(a == b); }
};

/** One entry of the JJ (county) table. Strings point to static UTF-8 data. */
struct County {
    std::string_view code;
    std::string_view name;
    std::optional<std::string_view> iso3166_2; // empty for the national code 70
    CountyType type;
    std::optional<Date> valid_until;           // last birth date for which the code can appear

    static County from_c(const cnp_county &c) {
        County r{c.code, c.name, std::nullopt, static_cast<CountyType>(c.type), std::nullopt};
        if (c.iso3166_2 != nullptr) r.iso3166_2 = c.iso3166_2;
        if (c.valid_until.year != 0) r.valid_until = Date{c.valid_until.year, c.valid_until.month, c.valid_until.day};
        return r;
    }

    friend bool operator==(const County &a, const County &b) { return a.code == b.code; }
};

/** Everything a valid CNP encodes. */
struct Info {
    std::string cnp;
    Sex sex;
    Date birth_date;
    int age;               // full years at the reference date
    bool century_inferred; // true for foreign residents (S = 7/8)
    bool resident;         // true when S is 7 or 8
    County county;
    int sequence;          // NNN, 1 to 999
    int control_digit;     // C, 0 to 9
};

/** Outcome of validate(). Converts to true when the CNP is valid. */
struct ValidationResult {
    bool valid = false;
    std::optional<Error> error;
    std::string_view message;

    explicit operator bool() const { return valid; }
};

namespace detail {
inline cnp_error run(std::string_view cnp, const std::optional<Date> &reference_date, cnp_info *info) {
    // The C API reads a NUL-terminated string, so an embedded NUL is checked here,
    // in the same order as the C checks: length first, then digits.
    if (cnp.find('\0') != std::string_view::npos) {
        return cnp.size() != CNP_LENGTH ? CNP_INVALID_LENGTH : CNP_NON_DIGIT;
    }
    std::string s(cnp);
    cnp_date ref{};
    if (reference_date) ref = reference_date->to_c();
    cnp_error e = cnp_validate(s.c_str(), reference_date ? &ref : nullptr, info);
    if (e == CNP_INVALID_ARGUMENT) {
        throw std::invalid_argument("reference_date must be a real date, got " + reference_date->iso());
    }
    return e;
}
} // namespace detail

/**
 * Full validation with a machine-readable reason on failure. reference_date is
 * the "today" used to reject future birth dates, compute ages and infer the
 * century of foreign residents; it defaults to today.
 */
inline ValidationResult validate(std::string_view cnp, const std::optional<Date> &reference_date = std::nullopt) {
    cnp_error e = detail::run(cnp, reference_date, nullptr);
    if (e == CNP_OK) return {true, std::nullopt, {}};
    return {false, static_cast<Error>(e), cnp_error_message(e)};
}

/** True when cnp is a valid Romanian CNP. */
inline bool is_valid(std::string_view cnp, const std::optional<Date> &reference_date = std::nullopt) {
    return detail::run(cnp, reference_date, nullptr) == CNP_OK;
}

/** Everything a valid CNP encodes, or std::nullopt (use validate() to learn why). */
inline std::optional<Info> parse(std::string_view cnp, const std::optional<Date> &reference_date = std::nullopt) {
    cnp_info i;
    if (detail::run(cnp, reference_date, &i) != CNP_OK) return std::nullopt;
    return Info{i.cnp,
                static_cast<Sex>(i.sex),
                Date{i.birth_date.year, i.birth_date.month, i.birth_date.day},
                i.age,
                i.century_inferred,
                i.resident,
                County::from_c(*i.county),
                i.sequence,
                i.control_digit};
}

/** The "magic number": weights applied to the first 12 digits. */
inline constexpr std::string_view CONTROL_KEY = CNP_CONTROL_KEY;

/** Control digit for the first 12 digits; throws std::invalid_argument unless exactly 12 digits. */
inline int compute_control_digit(std::string_view first12) {
    std::string s(first12); // an embedded NUL is not a digit, so the C function rejects it
    int c = cnp_compute_control_digit(s.c_str());
    if (c < 0) throw std::invalid_argument("compute_control_digit expects exactly 12 digits");
    return c;
}

/** Looks up a JJ code ("01" to "52", "70"). */
inline std::optional<County> get_county(std::string_view code) {
    const cnp_county *c = cnp_get_county(std::string(code).c_str());
    if (c == nullptr) return std::nullopt;
    return County::from_c(*c);
}

/** The full JJ table. */
inline std::vector<County> counties() {
    size_t n = 0;
    const cnp_county *all = cnp_counties(&n);
    std::vector<County> out;
    out.reserve(n);
    for (size_t i = 0; i < n; i++) out.push_back(County::from_c(all[i]));
    return out;
}

/** Seedable random generator for reproducible mock data (SplitMix64, not cryptographic). */
class Rng {
public:
    explicit Rng(std::uint64_t seed) { cnp_rng_seed(&rng_, seed); }
    cnp_rng *get() { return &rng_; }

private:
    cnp_rng rng_;
};

struct GenerateOptions {
    std::optional<Sex> sex;              // random when empty
    std::optional<Date> birth_date;      // exact date, overrides min_age / max_age
    int min_age = 0;                     // full years at reference_date
    int max_age = 100;
    std::optional<std::string> county;   // two-digit JJ code; random (never "70") when empty
    bool resident = false;               // foreign resident (S = 7/8)
    std::optional<int> sequence;         // NNN 1-999; random when empty
    std::optional<Date> reference_date;  // today when empty
    Rng *rng = nullptr;                  // nullptr = internal generator (not thread-safe)
};

/**
 * Builds a valid CNP from preferences. Every field you leave out is random.
 * Throws std::invalid_argument when the options are invalid or contradictory.
 *
 * Generated numbers are structurally valid and may belong to a real person:
 * use them for tests and mock data only.
 */
inline std::string generate(const GenerateOptions &options = {}) {
    cnp_generate_options o = cnp_generate_defaults();
    cnp_date birth{}, ref{};
    if (options.sex) o.sex = static_cast<cnp_sex>(*options.sex);
    if (options.birth_date) {
        birth = options.birth_date->to_c();
        o.birth_date = &birth;
    }
    o.min_age = options.min_age;
    o.max_age = options.max_age;
    if (options.county) o.county = options.county->c_str();
    o.resident = options.resident;
    if (options.sequence) {
        if (*options.sequence < 1 || *options.sequence > 999) {
            throw std::invalid_argument("sequence must be an integer between 1 and 999, got " +
                                        std::to_string(*options.sequence));
        }
        o.sequence = *options.sequence;
    }
    if (options.reference_date) {
        ref = options.reference_date->to_c();
        o.reference_date = &ref;
    }
    if (options.rng != nullptr) o.rng = options.rng->get();

    char out[CNP_LENGTH + 1];
    char message[256];
    if (cnp_generate(&o, out, message, sizeof message) != CNP_OK) throw std::invalid_argument(message);
    return out;
}

} // namespace romanian_cnp

#endif // ROMANIAN_CNP_HPP
