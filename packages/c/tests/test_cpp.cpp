// C++ tests.
// The "api" section mirrors packages/python/tests/test_api.py, packages/javascript/test/api.test.ts
// and packages/php/tests/ApiTest.php one-to-one: keep the files in sync.
#include "romanian_cnp/cnp.hpp"

#include "mini_test.hpp"
#include "test_vectors.h"

#include <ostream>
#include <set>

namespace romanian_cnp {
std::ostream &operator<<(std::ostream &o, const Date &d) { return o << d.iso(); }
std::ostream &operator<<(std::ostream &o, Sex s) { return o << to_string(s); }
std::ostream &operator<<(std::ostream &o, CountyType t) { return o << to_string(t); }
std::ostream &operator<<(std::ostream &o, Error e) { return o << error_code(e); }
std::ostream &operator<<(std::ostream &o, const std::optional<Error> &e) { return e ? o << *e : o << "(none)"; }
} // namespace romanian_cnp

namespace cnp = romanian_cnp;
using cnp::Date;

static const Date REF{2026, 12, 1};

// ---- shared test vectors ----------------------------------------------------------

static const bool vectors_registered = [] {
    const Date ref{VECTORS_REFERENCE_DATE.year, VECTORS_REFERENCE_DATE.month, VECTORS_REFERENCE_DATE.day};
    for (const auto &v : VALID_VECTORS) {
        mini_test::add(std::string("vectors/valid ") + v.cnp + " " + v.description, [v, ref] {
            CHECK(cnp::validate(v.cnp, ref).valid);
            CHECK(cnp::is_valid(v.cnp, ref));
            auto info = cnp::parse(v.cnp, ref);
            CHECK(info.has_value());
            CHECK_EQ(info->sex, static_cast<cnp::Sex>(v.sex));
            CHECK_EQ(info->birth_date, (Date{v.birth_date.year, v.birth_date.month, v.birth_date.day}));
            CHECK_EQ(info->century_inferred, v.century_inferred);
            CHECK_EQ(info->resident, v.resident);
            CHECK_EQ(info->county.code, std::string_view(v.county_code));
            CHECK_EQ(info->sequence, v.sequence);
        });
    }
    for (const auto &v : INVALID_VECTORS) {
        mini_test::add(std::string("vectors/invalid '") + v.cnp + "' " + v.description, [v, ref] {
            auto result = cnp::validate(v.cnp, ref);
            CHECK(!result.valid);
            CHECK(result.error.has_value());
            CHECK_EQ(cnp::error_code(*result.error), std::string_view(v.error));
            CHECK(!cnp::is_valid(v.cnp, ref));
            CHECK(!cnp::parse(v.cnp, ref).has_value());
        });
    }
    return true;
}();

// ---- compute_control_digit -----------------------------------------------------------

TEST(control_digit_applies_the_weights) {
    // 1*2 + 9*7 + 0*9 + 0*1 + 1*4 + 0*6 + 1*3 + 1*5 + 2*8 + 0*2 + 0*7 + 1*9 = 102; 102 % 11 = 3
    CHECK_EQ(cnp::CONTROL_KEY, std::string_view("279146358279"));
    CHECK_EQ(cnp::compute_control_digit("190010112001"), 3);
}

TEST(control_digit_remainder_10_becomes_1) { CHECK_EQ(cnp::compute_control_digit("190010112003"), 1); }

static const bool control_digit_cases = [] {
    const std::pair<const char *, std::string_view> cases[] = {
        {"11 digits", "19001011200"},
        {"13 digits", "1900101120011"},
        {"a letter", "19001011200A"},
        {"an embedded NUL", std::string_view("19001011200\0", 12)},
    };
    for (const auto &[label, bad] : cases) {
        mini_test::add(std::string("control_digit_rejects_anything_but_12_digits: ") + label, [bad = bad] {
            CHECK_THROWS(std::invalid_argument, "12 digits", cnp::compute_control_digit(bad));
        });
    }
    return true;
}();

// ---- validate / is_valid ------------------------------------------------------------------

TEST(rejects_null_pointers_cnp_validate) { CHECK_EQ(cnp_validate(nullptr, nullptr, nullptr), CNP_NOT_A_STRING); }
TEST(rejects_null_pointers_cnp_is_valid) { CHECK(!cnp_is_valid(nullptr, nullptr)); }
TEST(rejects_null_pointers_cnp_compute_control_digit) { CHECK_EQ(cnp_compute_control_digit(nullptr), -1); }

TEST(result_has_valid_flag_error_and_message) {
    CHECK(cnp::validate("1900101120013", REF));
    auto result = cnp::validate("1900101120014", REF);
    CHECK(!result);
    CHECK(result.message.find("control digit") != std::string_view::npos);
    CHECK_EQ(cnp::error_code(*result.error), std::string_view("INVALID_CONTROL_DIGIT"));
}

TEST(reference_date_accepts_date_and_parsed_string) {
    CHECK(cnp::is_valid("5000229400502", Date{2026, 12, 1}));
    CHECK(cnp::is_valid("5000229400502", Date::parse("2026-12-01")));
}

static const bool malformed_date_cases = [] {
    for (const char *bad : {"2026-02-30", "2026-1-1", "20261201", "not a date"}) {
        mini_test::add(std::string("rejects_malformed_reference_date: ") + bad, [bad] {
            CHECK_THROWS(std::invalid_argument, "YYYY-MM-DD", Date::parse(bad));
            if (std::string_view(bad) == "2026-02-30") {
                CHECK_THROWS(std::invalid_argument, "reference_date", cnp::validate("5000229400502", Date{2026, 2, 30}));
            }
        });
    }
    return true;
}();

TEST(default_reference_date_is_today) { CHECK(cnp::is_valid(cnp::generate())); }

// ---- parse --------------------------------------------------------------------------------

TEST(parse_returns_every_component) {
    auto info = cnp::parse("2851231431232", REF);
    CHECK(info.has_value());
    CHECK_EQ(info->cnp, std::string("2851231431232"));
    CHECK_EQ(info->sex, cnp::Sex::Female);
    CHECK_EQ(info->birth_date, (Date{1985, 12, 31}));
    CHECK_EQ(info->age, 40);
    CHECK(!info->century_inferred);
    CHECK(!info->resident);
    CHECK(info->county == *cnp::get_county("43"));
    CHECK_EQ(info->county.name, std::string_view("Bucure\xc8\x99ti, Sectorul 3"));
    CHECK_EQ(info->sequence, 123);
    CHECK_EQ(info->control_digit, 2);
}

TEST(age_around_the_birthday) {
    CHECK_EQ(cnp::parse("1900101120013", Date{2026, 12, 31})->age, 36);
    CHECK_EQ(cnp::parse("1900101120013", Date{2027, 1, 1})->age, 37);
}

TEST(national_code_70) {
    auto county = cnp::parse("6240615700018", REF)->county;
    CHECK_EQ(county.code, std::string_view("70"));
    CHECK_EQ(county.type, cnp::CountyType::National);
    CHECK(!county.iso3166_2.has_value());
}

TEST(parse_result_is_a_copy) {
    auto info = cnp::parse("1900101120013", REF);
    info->sex = cnp::Sex::Female; // changing our copy...
    CHECK_EQ(cnp::parse("1900101120013", REF)->sex, cnp::Sex::Male); // ...does not change the next result
}

// ---- counties ---------------------------------------------------------------------------

TEST(county_table) {
    auto all = cnp::counties();
    CHECK_EQ(all.size(), static_cast<std::size_t>(51));
    std::size_t real_counties = 0;
    for (const auto &c : all) real_counties += c.type == cnp::CountyType::County;
    CHECK_EQ(real_counties, static_cast<std::size_t>(41));
    CHECK_EQ(*cnp::get_county("47")->valid_until, (Date{1979, 8, 3}));
    CHECK(!cnp::get_county("99").has_value());
}

TEST(county_table_cannot_be_modified) {
    auto all = cnp::counties();
    all[0].name = "x"; // a copy...
    CHECK_EQ(cnp::counties()[0].name, std::string_view("Alba")); // ...the table itself is const
}

// ---- generate -------------------------------------------------------------------------------

TEST(generate_property) {
    cnp::Rng rng(42);
    for (int i = 0; i < 5000; i++) {
        bool resident = i % 4 == 0;
        cnp::Sex sex = i % 2 == 0 ? cnp::Sex::Male : cnp::Sex::Female;
        cnp::GenerateOptions o;
        o.sex = sex;
        o.resident = resident;
        o.max_age = resident ? 99 : 120;
        o.reference_date = REF;
        o.rng = &rng;
        std::string c = cnp::generate(o);
        auto info = cnp::parse(c, REF);
        CHECK(info.has_value());
        CHECK_EQ(info->sex, sex);
        CHECK_EQ(info->resident, resident);
        CHECK(info->county.code != "70");
    }
}

TEST(generate_is_reproducible_with_a_seed) {
    auto run = [] {
        cnp::Rng rng(7);
        cnp::GenerateOptions o;
        o.reference_date = REF;
        o.rng = &rng;
        return std::vector<std::string>{cnp::generate(o), cnp::generate(o), cnp::generate(o)};
    };
    CHECK(run() == run());
}

TEST(generate_exact_options) {
    cnp::GenerateOptions o;
    o.sex = cnp::Sex::Female;
    o.birth_date = Date{2000, 2, 29};
    o.county = "12";
    o.sequence = 7;
    o.reference_date = REF;
    std::string c = cnp::generate(o);
    CHECK_EQ(c.substr(0, 12), std::string("600022912007"));
    CHECK_EQ(cnp::parse(c, REF)->birth_date, (Date{2000, 2, 29}));
}

TEST(generate_age_range) {
    cnp::Rng rng(7);
    cnp::GenerateOptions o;
    o.min_age = 18;
    o.max_age = 25;
    o.reference_date = REF;
    o.rng = &rng;
    for (int i = 0; i < 1000; i++) {
        auto info = cnp::parse(cnp::generate(o), REF);
        CHECK(info.has_value());
        CHECK(info->age >= 18 && info->age <= 25);
    }
}

static const bool century_cases = [] {
    struct Case {
        const char *label;
        cnp::Sex sex;
        Date birth;
        bool resident;
        char first_digit;
    };
    const Case cases[] = {
        {"male 1850", cnp::Sex::Male, {1850, 6, 1}, false, '3'},
        {"female 1950", cnp::Sex::Female, {1950, 6, 1}, false, '2'},
        {"male 2010", cnp::Sex::Male, {2010, 6, 1}, false, '5'},
        {"female resident 2010", cnp::Sex::Female, {2010, 6, 1}, true, '8'},
    };
    for (const Case &c : cases) {
        mini_test::add(std::string("generate_century_digit: ") + c.label, [c] {
            cnp::GenerateOptions o;
            o.sex = c.sex;
            o.birth_date = c.birth;
            o.resident = c.resident;
            o.reference_date = REF;
            CHECK_EQ(cnp::generate(o)[0], c.first_digit);
        });
    }
    return true;
}();

TEST(generate_defunct_sectors) {
    cnp::GenerateOptions o;
    o.reference_date = REF;
    o.county = "48";
    o.birth_date = Date{1979, 8, 3};
    CHECK(cnp::is_valid(cnp::generate(o), REF));
    // Regression: with a random birth date, county 47 used to fail whenever the date fell after 1979.
    cnp::Rng rng(3);
    cnp::GenerateOptions random_date;
    random_date.county = "47";
    random_date.reference_date = REF;
    random_date.rng = &rng;
    for (int i = 0; i < 200; i++) CHECK(cnp::is_valid(cnp::generate(random_date), REF));
    random_date.max_age = 30;
    CHECK_THROWS(std::invalid_argument, "Could not generate", cnp::generate(random_date));
    o.county = "47";
    o.birth_date = Date{1979, 8, 4};
    CHECK_THROWS(std::invalid_argument, "1979-08-03", cnp::generate(o));
}

TEST(generate_refuses_resident_dates_that_cannot_round_trip) {
    // The second case is a regression: with sector 47 (valid only until 1979) the message used to say "an invalid date".
    for (const char *county : {static_cast<const char *>(nullptr), "47"}) {
        cnp::GenerateOptions o;
        o.resident = true;
        o.birth_date = Date{1920, 1, 1};
        o.reference_date = REF;
        if (county != nullptr) o.county = county;
        CHECK_THROWS(std::invalid_argument, "2020-01-01", cnp::generate(o));
    }
}

static const bool bad_option_cases = [] {
    using Setter = void (*)(cnp::GenerateOptions &);
    const std::pair<const char *, Setter> cases[] = {
        {"unknown county", [](cnp::GenerateOptions &o) { o.county = "99"; }},
        {"sequence 0", [](cnp::GenerateOptions &o) { o.sequence = 0; }},
        {"sequence 1000", [](cnp::GenerateOptions &o) { o.sequence = 1000; }},
        {"min age above max age", [](cnp::GenerateOptions &o) { o.min_age = 30; o.max_age = 20; }},
        {"birth date after reference date", [](cnp::GenerateOptions &o) { o.birth_date = Date{2030, 1, 1}; o.reference_date = REF; }},
        {"birth year before 1800", [](cnp::GenerateOptions &o) { o.birth_date = Date{1799, 12, 31}; o.reference_date = Date{1850, 1, 1}; }},
        {"unknown sex", [](cnp::GenerateOptions &o) { o.sex = static_cast<cnp::Sex>(5); }},
    };
    for (const auto &[label, set] : cases) {
        mini_test::add(std::string("generate_rejects_bad_options: ") + label, [set = set] {
            cnp::GenerateOptions o;
            set(o);
            CHECK_THROWS(std::invalid_argument, "", cnp::generate(o));
        });
    }
    return true;
}();

int main() { return mini_test::run_all(); }
