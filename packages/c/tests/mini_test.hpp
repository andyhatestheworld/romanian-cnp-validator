// A tiny test harness so the C/C++ package needs no third-party dependency.
#ifndef ROMANIAN_CNP_MINI_TEST_HPP
#define ROMANIAN_CNP_MINI_TEST_HPP

#include <cstdio>
#include <exception>
#include <functional>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace mini_test {

struct Failure {
    std::string message;
};

struct Case {
    std::string name;
    std::function<void()> body;
};

inline std::vector<Case> &registry() {
    static std::vector<Case> cases;
    return cases;
}

inline void add(std::string name, std::function<void()> body) {
    registry().push_back({std::move(name), std::move(body)});
}

struct Registrar {
    Registrar(const char *name, void (*body)()) { add(name, body); }
};

inline int run_all() {
    int failed = 0;
    for (const Case &c : registry()) {
        try {
            c.body();
        } catch (const Failure &f) {
            failed++;
            std::printf("FAIL  %s\n      %s\n", c.name.c_str(), f.message.c_str());
        } catch (const std::exception &e) {
            failed++;
            std::printf("FAIL  %s\n      unexpected exception: %s\n", c.name.c_str(), e.what());
        }
    }
    std::size_t total = registry().size();
    if (failed == 0) {
        std::printf("PASS: all %zu tests passed.\n", total);
        return 0;
    }
    std::printf("FAIL: %d of %zu tests failed.\n", failed, total);
    return 1;
}

template <typename A, typename B>
std::string describe(const A &a, const B &b) {
    std::ostringstream out;
    out << "expected " << b << ", got " << a;
    return out.str();
}

} // namespace mini_test

#define MT_CONCAT2(a, b) a##b
#define MT_CONCAT(a, b) MT_CONCAT2(a, b)

#define TEST(name)                                                                  \
    static void name();                                                             \
    static const mini_test::Registrar MT_CONCAT(mt_registrar_, name)(#name, name);  \
    static void name()

#define MT_WHERE (std::string(__FILE__) + ":" + std::to_string(__LINE__) + ": ")

#define CHECK(expr)                                                                 \
    do {                                                                            \
        if (!(expr)) throw mini_test::Failure{MT_WHERE + "CHECK(" #expr ") failed"}; \
    } while (0)

#define CHECK_EQ(actual, expected)                                                  \
    do {                                                                            \
        /* copies, not references: `actual` may be a part of a temporary */      \
        const auto mt_a = (actual);                                                 \
        const auto mt_b = (expected);                                               \
        if (!(mt_a == mt_b))                                                        \
            throw mini_test::Failure{MT_WHERE + #actual ": " + mini_test::describe(mt_a, mt_b)}; \
    } while (0)

/* Expects `statement` to throw an exception of `type` whose what() contains `substring`. */
#define CHECK_THROWS(type, substring, statement)                                    \
    do {                                                                            \
        bool mt_thrown = false;                                                     \
        try {                                                                       \
            statement;                                                              \
        } catch (const type &mt_e) {                                                \
            mt_thrown = true;                                                       \
            if (std::string(mt_e.what()).find(substring) == std::string::npos)      \
                throw mini_test::Failure{MT_WHERE + "message \"" + mt_e.what() +    \
                                         "\" does not contain \"" + (substring) + "\""}; \
        }                                                                           \
        if (!mt_thrown) throw mini_test::Failure{MT_WHERE + "expected " #type " from " #statement}; \
    } while (0)

#endif
