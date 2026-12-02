// Terminal playground for the C/C++ package (C++17 API on top of the C library).
//
// Build it with CMake (it is part of packages/c):
//
//     cmake -S packages/c -B build/c
//     cmake --build build/c
//
// then run it without arguments for a menu, or call a command directly:
//
//     cnp_playground validate 1900101120013
//     cnp_playground generate --sex=female --min-age=18 --max-age=30 --count=5 --seed=42
//     cnp_playground test vectors
//     cnp_playground test mine                 # runs examples/c/my_tests.txt
//     cnp_playground test stress --count=20000
//
// The test commands exit with code 1 when a test fails.
#include "romanian_cnp/cnp.hpp"
#include "test_vectors.h"

#include <chrono>
#include <cstdio>
#include <fstream>
#include <functional>
#include <iostream>
#include <map>
#include <random>
#include <sstream>
#include <string>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

#ifndef CNP_PLAYGROUND_TESTS_FILE
#define CNP_PLAYGROUND_TESTS_FILE "examples/c/my_tests.txt"
#endif

namespace cnp = romanian_cnp;

namespace {

struct Outcome {
    std::string name;
    std::string input;
    bool passed;
    std::string details;
};

std::string bool_text(bool b) { return b ? "true" : "false"; }

void print_info(const cnp::Info &info) {
    const cnp::County &c = info.county;
    char sequence[4];
    std::snprintf(sequence, sizeof sequence, "%03d", info.sequence);
    const std::pair<const char *, std::string> rows[] = {
        {"sex", std::string(cnp::to_string(info.sex))},
        {"birth date", info.birth_date.iso()},
        {"age", std::to_string(info.age)},
        {"century inferred", bool_text(info.century_inferred)},
        {"resident", bool_text(info.resident)},
        {"county", std::string(c.code) + " - " + std::string(c.name) + " (" +
                       std::string(c.iso3166_2.value_or("no ISO code")) + ", " + std::string(cnp::to_string(c.type)) + ")"},
        {"sequence", sequence},
        {"control digit", std::to_string(info.control_digit)},
    };
    for (const auto &[label, value] : rows) std::printf("  %-17s %s\n", label, value.c_str());
}

void check_cnp(const std::string &value, const std::optional<cnp::Date> &ref) {
    auto result = cnp::validate(value, ref);
    if (result) {
        std::printf("%s: VALID\n", value.c_str());
        print_info(*cnp::parse(value, ref));
    } else {
        std::printf("%s: INVALID (%s) %s\n", value.c_str(), std::string(cnp::error_code(*result.error)).c_str(),
                    std::string(result.message).c_str());
    }
}

std::vector<std::string> compare_fields(const cnp::Info &info, const std::map<std::string, std::string> &expected) {
    const std::map<std::string, std::string> actual = {
        {"sex", std::string(cnp::to_string(info.sex))},
        {"birthDate", info.birth_date.iso()},
        {"age", std::to_string(info.age)},
        {"county", std::string(info.county.code)},
        {"countyCode", std::string(info.county.code)},
        {"resident", bool_text(info.resident)},
        {"centuryInferred", bool_text(info.century_inferred)},
        {"sequence", std::to_string(info.sequence)},
    };
    const std::map<std::string, std::string> aliases = {
        {"birth_date", "birthDate"}, {"century_inferred", "centuryInferred"}, {"county_code", "countyCode"}};
    std::vector<std::string> problems;
    for (const auto &[raw_key, value] : expected) {
        auto alias = aliases.find(raw_key);
        const std::string key = alias != aliases.end() ? alias->second : raw_key;
        auto got = actual.find(key);
        if (got == actual.end()) {
            problems.push_back(key + ": unknown field");
        } else if (got->second != value) {
            problems.push_back(key + ": expected " + value + ", got " + got->second);
        }
    }
    return problems;
}

std::string join(const std::vector<std::string> &parts, const char *sep) {
    std::string out;
    for (std::size_t i = 0; i < parts.size(); i++) out += (i ? sep : "") + parts[i];
    return out;
}

std::pair<bool, std::string> run_case(const std::string &value, const std::string &expected,
                                      const std::map<std::string, std::string> &fields, const cnp::Date &ref) {
    cnp::ValidationResult result;
    try {
        result = cnp::validate(value, ref);
    } catch (const std::invalid_argument &e) {
        return {false, e.what()};
    }
    if (expected == "valid") {
        if (!result) return {false, "expected valid, got " + std::string(cnp::error_code(*result.error))};
        auto problems = compare_fields(*cnp::parse(value, ref), fields);
        return {problems.empty(), join(problems, "; ")};
    }
    if (result) return {false, "expected " + expected + ", but the CNP is valid"};
    std::string got(cnp::error_code(*result.error));
    if (got != expected) return {false, "expected " + expected + ", got " + got};
    return {true, ""};
}

int print_report(const std::vector<Outcome> &outcomes, bool verbose) {
    bool shown = false;
    int failed = 0;
    for (const Outcome &o : outcomes) {
        failed += !o.passed;
        if (!verbose && o.passed) continue;
        shown = true;
        std::printf("%s  %-15s %s\n", o.passed ? "PASS" : "FAIL", o.input.c_str(), o.name.c_str());
        if (!o.details.empty()) std::printf("      %s\n", o.details.c_str());
    }
    if (shown) std::printf("\n");
    if (failed > 0) {
        std::printf("FAIL: %d of %zu tests failed.\n", failed, outcomes.size());
        return 1;
    }
    std::printf("PASS: all %zu tests passed.\n", outcomes.size());
    return 0;
}

// ---- tests ------------------------------------------------------------------------------

int test_vectors(bool verbose) {
    const cnp::Date ref{VECTORS_REFERENCE_DATE.year, VECTORS_REFERENCE_DATE.month, VECTORS_REFERENCE_DATE.day};
    std::vector<Outcome> outcomes;
    for (const auto &v : VALID_VECTORS) {
        const std::map<std::string, std::string> fields = {
            {"sex", v.sex == CNP_SEX_MALE ? "male" : "female"},
            {"birthDate", cnp::Date{v.birth_date.year, v.birth_date.month, v.birth_date.day}.iso()},
            {"centuryInferred", bool_text(v.century_inferred)},
            {"resident", bool_text(v.resident)},
            {"countyCode", v.county_code},
            {"sequence", std::to_string(v.sequence)},
        };
        auto [ok, details] = run_case(v.cnp, "valid", fields, ref);
        outcomes.push_back({v.description, v.cnp, ok, details});
    }
    for (const auto &v : INVALID_VECTORS) {
        auto [ok, details] = run_case(v.cnp, v.error, {}, ref);
        outcomes.push_back({std::string(v.description) + " (" + v.error + ")", "'" + std::string(v.cnp) + "'", ok, details});
    }
    std::printf("Shared test vectors (reference date %s)\n\n", ref.iso().c_str());
    return print_report(outcomes, verbose);
}

int test_mine(const std::string &path, const std::optional<cnp::Date> &reference_date, bool verbose) {
    std::ifstream file(path);
    if (!file) {
        std::printf("%s not found.\n", path.c_str());
        return 1;
    }
    const cnp::Date ref = reference_date.value_or(cnp::Date::today());
    std::vector<Outcome> outcomes;
    std::string line;
    for (int number = 1; std::getline(file, line); number++) {
        std::istringstream words(line);
        std::vector<std::string> parts;
        for (std::string w; words >> w;) parts.push_back(w);
        if (parts.empty() || parts[0][0] == '#') continue;
        const std::string value = parts[0];
        const std::string expected = parts.size() > 1 ? parts[1] : "valid";
        std::map<std::string, std::string> fields;
        std::vector<std::string> unreadable;
        for (std::size_t i = 2; i < parts.size(); i++) {
            auto eq = parts[i].find('=');
            if (eq != std::string::npos && eq > 0) {
                fields[parts[i].substr(0, eq)] = parts[i].substr(eq + 1);
            } else {
                unreadable.push_back(parts[i]);
            }
        }
        std::vector<std::string> rest(parts.begin() + 1, parts.end());
        const std::string name = "line " + std::to_string(number) + ": " + (rest.empty() ? "valid" : join(rest, " "));
        if (!unreadable.empty()) {
            outcomes.push_back({name, value, false, "cannot read \"" + join(unreadable, " ") + "\", use key=value"});
            continue;
        }
        auto [ok, details] = run_case(value, expected, fields, ref);
        outcomes.push_back({name, value, ok, details});
    }
    if (outcomes.empty()) {
        std::printf("No tests to run.\n");
        return 0;
    }
    auto slash = path.find_last_of("/\\");
    std::printf("Your tests from %s (reference date %s)\n\n",
                (slash == std::string::npos ? path : path.substr(slash + 1)).c_str(), ref.iso().c_str());
    return print_report(outcomes, verbose);
}

int test_stress(long count, std::optional<std::uint64_t> seed) {
    const std::uint64_t base_seed =
        seed.value_or(static_cast<std::uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count()));
    cnp::Rng rng(base_seed);                 // used by generate()
    std::mt19937_64 choices(base_seed ^ 1);  // picks the random options
    auto pick = [&choices](int n) { return std::uniform_int_distribution<int>(0, n - 1)(choices); };
    std::vector<std::string> codes;
    for (const auto &c : cnp::counties()) {
        if (c.code != "47" && c.code != "48") codes.emplace_back(c.code);
    }
    const cnp::Date ref = cnp::Date::today();
    std::vector<Outcome> failures;
    auto started = std::chrono::steady_clock::now();
    for (long i = 0; i < count && failures.size() < 20; i++) {
        cnp::GenerateOptions o;
        o.sex = pick(2) == 0 ? cnp::Sex::Male : cnp::Sex::Female;
        o.resident = pick(4) == 0;
        o.county = codes[static_cast<std::size_t>(pick(static_cast<int>(codes.size())))];
        o.min_age = 18;
        o.max_age = 80;
        o.reference_date = ref;
        o.rng = &rng;
        const std::string options = "sex=" + std::string(cnp::to_string(*o.sex)) + " resident=" + bool_text(o.resident) +
                                    " county=" + *o.county + " age=18-80";
        std::string value;
        try {
            value = cnp::generate(o);
        } catch (const std::invalid_argument &e) {
            failures.push_back({options, "(none)", false, e.what()});
            continue;
        }
        auto info = cnp::parse(value, ref);
        std::vector<std::string> problems;
        if (!info) {
            problems.push_back(std::string(cnp::error_code(*cnp::validate(value, ref).error)));
        } else {
            problems = compare_fields(*info, {{"sex", std::string(cnp::to_string(*o.sex))},
                                              {"resident", bool_text(o.resident)},
                                              {"county", *o.county}});
            if (info->age < 18 || info->age > 80) problems.push_back("age " + std::to_string(info->age) + " outside 18-80");
        }
        if (!problems.empty()) failures.push_back({options, value, false, join(problems, "; ")});
    }
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - started).count();
    if (failures.empty()) {
        std::printf("PASS: %ld generated CNPs, all valid and matching their options (%lld ms).\n", count,
                    static_cast<long long>(ms));
        return 0;
    }
    print_report(failures, false);
    return 1;
}

// ---- interactive menu ---------------------------------------------------------------------

std::string ask(const std::string &prompt, const std::string &fallback = "") {
    std::printf("%s%s: ", prompt.c_str(), fallback.empty() ? "" : (" [" + fallback + "]").c_str());
    std::fflush(stdout);
    std::string line;
    if (!std::getline(std::cin, line)) throw std::runtime_error("end of input");
    auto first = line.find_first_not_of(" \t\r");
    auto last = line.find_last_not_of(" \t\r");
    line = first == std::string::npos ? "" : line.substr(first, last - first + 1);
    return line.empty() ? fallback : line;
}

void menu_generate() {
    cnp::GenerateOptions o;
    std::string sex = ask("Sex (male/female, empty = any)");
    if (sex == "male") o.sex = cnp::Sex::Male;
    if (sex == "female") o.sex = cnp::Sex::Female;
    o.min_age = std::stoi(ask("Minimum age", "0"));
    o.max_age = std::stoi(ask("Maximum age", "100"));
    std::string county = ask("County code (empty = any)");
    if (!county.empty()) o.county = county;
    o.resident = ask("Foreign resident? (y/n)", "n")[0] == 'y';
    int count = std::stoi(ask("How many", "5"));
    for (int i = 0; i < count; i++) std::printf("%s\n", cnp::generate(o).c_str());
}

int menu() {
    const std::vector<std::pair<std::string, std::function<void()>>> actions = {
        {"Validate & parse a CNP", [] { check_cnp(ask("CNP"), std::nullopt); }},
        {"Generate CNPs", [] { menu_generate(); }},
        {"Run the shared test vectors", [] { test_vectors(true); }},
        {"Run your own tests (my_tests.txt)", [] { test_mine(CNP_PLAYGROUND_TESTS_FILE, std::nullopt, true); }},
        {"Run the generator stress test", [] { test_stress(std::stol(ask("How many", "10000")), std::nullopt); }},
    };
    std::printf("Romanian CNP Validator: C/C++ playground\n");
    while (true) {
        std::printf("\n");
        for (std::size_t i = 0; i < actions.size(); i++) std::printf("  %zu. %s\n", i + 1, actions[i].first.c_str());
        std::printf("  q. Quit\n\n");
        std::string choice = ask("Choose");
        if (choice == "q" || choice == "quit" || choice == "exit") return 0;
        std::size_t index = choice.size() == 1 && choice[0] >= '1' && choice[0] <= '9' ? static_cast<std::size_t>(choice[0] - '1') : 99;
        if (index >= actions.size()) {
            std::printf("Unknown choice.\n");
            continue;
        }
        std::printf("\n");
        try {
            actions[index].second();
        } catch (const std::invalid_argument &e) {
            std::printf("Error: %s\n", e.what());
        }
    }
}

int usage() {
    std::printf(
        "Usage:\n"
        "  cnp_playground                                  interactive menu\n"
        "  cnp_playground validate CNP [CNP ...] [--date=YYYY-MM-DD]\n"
        "  cnp_playground generate [--sex=male|female] [--birth-date=YYYY-MM-DD]\n"
        "        [--min-age=N] [--max-age=N] [--county=JJ] [--resident] [--count=N] [--seed=N] [--date=YYYY-MM-DD]\n"
        "  cnp_playground test vectors [-v]\n"
        "  cnp_playground test mine [FILE] [--date=YYYY-MM-DD] [-v]\n"
        "  cnp_playground test stress [--count=N] [--seed=N]\n");
    return 2;
}

} // namespace

int main(int argc, char **argv) {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8); // county names have diacritics
#endif
    std::vector<std::string> args;
    std::map<std::string, std::string> opt;
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a.rfind("--", 0) == 0) {
            auto eq = a.find('=');
            opt[a.substr(2, eq == std::string::npos ? std::string::npos : eq - 2)] =
                eq == std::string::npos ? "true" : a.substr(eq + 1);
        } else if (a == "-v") {
            opt["verbose"] = "true";
        } else {
            args.push_back(a);
        }
    }
    const bool verbose = opt.count("verbose") > 0;
    try {
        std::optional<cnp::Date> date;
        if (opt.count("date")) date = cnp::Date::parse(opt["date"]);
        if (args.empty()) return menu();
        if (args[0] == "validate") {
            for (std::size_t i = 1; i < args.size(); i++) check_cnp(args[i], date);
            return 0;
        }
        if (args[0] == "generate") {
            std::optional<cnp::Rng> rng;
            if (opt.count("seed")) rng.emplace(std::stoull(opt["seed"]));
            cnp::GenerateOptions o;
            if (opt["sex"] == "male") o.sex = cnp::Sex::Male;
            if (opt["sex"] == "female") o.sex = cnp::Sex::Female;
            if (opt.count("birth-date")) o.birth_date = cnp::Date::parse(opt["birth-date"]);
            if (opt.count("min-age")) o.min_age = std::stoi(opt["min-age"]);
            if (opt.count("max-age")) o.max_age = std::stoi(opt["max-age"]);
            if (opt.count("county")) o.county = opt["county"];
            o.resident = opt.count("resident") > 0;
            o.reference_date = date;
            if (rng) o.rng = &*rng;
            long count = opt.count("count") ? std::stol(opt["count"]) : 1;
            for (long i = 0; i < count; i++) std::printf("%s\n", cnp::generate(o).c_str());
            return 0;
        }
        if (args[0] == "test" && args.size() >= 2) {
            if (args[1] == "vectors") return test_vectors(verbose);
            if (args[1] == "mine") return test_mine(args.size() > 2 ? args[2] : CNP_PLAYGROUND_TESTS_FILE, date, verbose);
            if (args[1] == "stress") {
                std::optional<std::uint64_t> seed;
                if (opt.count("seed")) seed = std::stoull(opt["seed"]);
                return test_stress(opt.count("count") ? std::stol(opt["count"]) : 10000, seed);
            }
        }
        return usage();
    } catch (const std::invalid_argument &e) {
        std::printf("Error: %s\n", e.what());
        return 1;
    } catch (const std::runtime_error &) {
        std::printf("\n");
        return 130;
    }
}
