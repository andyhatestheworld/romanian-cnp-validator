// Terminal playground for the Swift package. Uses the local source (Package.swift
// at the repository root builds it as the `cnp-playground` executable).
//
//   swift run -c release cnp-playground                                      interactive menu
//   swift run -c release cnp-playground validate 1900101120013
//   swift run -c release cnp-playground generate --sex=female --min-age=18 --max-age=30 --count=5 --seed=42
//   swift run -c release cnp-playground test vectors
//   swift run -c release cnp-playground test mine                             # runs examples/swift/my_tests.txt
//   swift run -c release cnp-playground test stress --count=20000
//
// The test commands exit with code 1 when a test fails.
import Foundation
import RomanianCnpValidator

struct Outcome {
    let name: String
    var input: String
    let passed: Bool
    let details: String
}

struct EndOfInput: Error {}

func findRoot() -> String {
    var dir = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
    while true {
        if FileManager.default.fileExists(atPath: dir.appendingPathComponent("spec/test-vectors.json").path) {
            return dir.path
        }
        let parent = dir.deletingLastPathComponent()
        if parent.path == dir.path { return FileManager.default.currentDirectoryPath }
        dir = parent
    }
}

let root = findRoot()
let myTests = URL(fileURLWithPath: root).appendingPathComponent("examples/swift/my_tests.txt").path

// ---- helpers ------------------------------------------------------------------------

func pad(_ text: String, _ width: Int) -> String {
    text + String(repeating: " ", count: max(0, width - text.count))
}

func check(_ cnp: String, _ reference: CnpDate?) {
    do {
        let i = try Cnp.parse(cnp, at: reference)
        print("\(cnp): VALID")
        let seq = String(i.sequence)
        let rows: [(String, String)] = [
            ("sex", i.sex.description),
            ("birth date", i.birthDate.description),
            ("age", String(i.age)),
            ("century inferred", String(i.centuryInferred)),
            ("resident", String(i.resident)),
            ("county", "\(i.county.code) - \(i.county.name) (\(i.county.iso3166_2 ?? "no ISO code"), \(i.county.type))"),
            ("sequence", String(repeating: "0", count: 3 - seq.count) + seq),
            ("control digit", String(i.controlDigit)),
        ]
        for (label, value) in rows { print("  \(pad(label, 17)) \(value)") }
    } catch let error as CnpError {
        print("\(cnp): INVALID (\(error.code)) \(error.message)")
    } catch {
        print("\(cnp): \(error)")
    }
}

func compareFields(_ info: CnpInfo, _ expected: [String: String]) -> [String] {
    let actual: [String: String] = [
        "sex": info.sex.description,
        "birthDate": info.birthDate.description,
        "age": String(info.age),
        "county": info.county.code,
        "countyCode": info.county.code,
        "resident": String(info.resident),
        "centuryInferred": String(info.centuryInferred),
        "sequence": String(info.sequence),
    ]
    let aliases = ["birth_date": "birthDate", "century_inferred": "centuryInferred", "county_code": "countyCode"]
    var problems: [String] = []
    for (raw, value) in expected.sorted(by: { $0.key < $1.key }) {
        let key = aliases[raw] ?? raw
        guard let got = actual[key] else {
            problems.append("\(key): unknown field")
            continue
        }
        if got != value && got != value.lowercased() { problems.append("\(key): expected \(value), got \(got)") }
    }
    return problems
}

func runCase(_ name: String, _ cnp: String, _ expected: String, _ fields: [String: String], _ reference: CnpDate) -> Outcome {
    let error = Cnp.validationError(cnp, at: reference)
    if expected == "valid" {
        if let error { return Outcome(name: name, input: cnp, passed: false, details: "expected valid, got \(error.code)") }
        let problems = compareFields(try! Cnp.parse(cnp, at: reference), fields)
        return Outcome(name: name, input: cnp, passed: problems.isEmpty, details: problems.joined(separator: "; "))
    }
    guard let error else {
        return Outcome(name: name, input: cnp, passed: false, details: "expected \(expected), but the CNP is valid")
    }
    if error.code != expected {
        return Outcome(name: name, input: cnp, passed: false, details: "expected \(expected), got \(error.code)")
    }
    return Outcome(name: name, input: cnp, passed: true, details: "")
}

func report(_ outcomes: [Outcome], verbose: Bool) -> Int32 {
    let shown = outcomes.filter { verbose || !$0.passed }
    for o in shown {
        print("\(o.passed ? "PASS" : "FAIL")  \(pad(o.input, 15)) \(o.name)")
        if !o.details.isEmpty { print("      \(o.details)") }
    }
    if !shown.isEmpty { print("") }
    let failed = outcomes.filter { !$0.passed }.count
    if failed > 0 {
        print("FAIL: \(failed) of \(outcomes.count) tests failed.")
        return 1
    }
    print("PASS: all \(outcomes.count) tests passed.")
    return 0
}

// ---- tests ------------------------------------------------------------------------------

/// spec/test-vectors.json, decoded with types (untyped JSON would read the number 1 as `true`).
struct Vectors: Decodable {
    struct Expected: Decodable {
        let sex: String
        let birthDate: String
        let centuryInferred: Bool
        let resident: Bool
        let countyCode: String
        let sequence: Int
    }
    struct Valid: Decodable {
        let cnp: String
        let description: String
        let expected: Expected
    }
    struct Invalid: Decodable {
        let cnp: String
        let description: String
        let error: String
    }
    let referenceDate: String
    let valid: [Valid]
    let invalid: [Invalid]
}

func testVectors(verbose: Bool) -> Int32 {
    let url = URL(fileURLWithPath: root).appendingPathComponent("spec/test-vectors.json")
    guard let data = try? Data(contentsOf: url), let v = try? JSONDecoder().decode(Vectors.self, from: data),
          let reference = CnpDate(iso: v.referenceDate) else {
        print("Error: cannot read spec/test-vectors.json")
        return 1
    }
    var outcomes: [Outcome] = []
    for c in v.valid {
        let e = c.expected
        let expected = [
            "sex": e.sex, "birthDate": e.birthDate, "centuryInferred": String(e.centuryInferred),
            "resident": String(e.resident), "countyCode": e.countyCode, "sequence": String(e.sequence),
        ]
        outcomes.append(runCase(c.description, c.cnp, "valid", expected, reference))
    }
    for c in v.invalid {
        var o = runCase("\(c.description) (\(c.error))", c.cnp, c.error, [:], reference)
        o.input = "'\(c.cnp)'"
        outcomes.append(o)
    }
    print("Shared test vectors (reference date \(reference))\n")
    return report(outcomes, verbose: verbose)
}

func testMine(_ path: String, _ referenceDate: CnpDate?, verbose: Bool) -> Int32 {
    guard let data = FileManager.default.contents(atPath: path) else {
        print("\(path) not found.")
        return 1
    }
    let reference = referenceDate ?? .today()
    var outcomes: [Outcome] = []
    let lines = String(decoding: data, as: UTF8.self).split(separator: "\n", omittingEmptySubsequences: false)
    for (index, line) in lines.enumerated() {
        let parts = line.split(whereSeparator: { $0 == " " || $0 == "\t" || $0 == "\r" }).map(String.init)
        guard let cnp = parts.first, !cnp.hasPrefix("#") else { continue }
        let expected = parts.count > 1 ? parts[1] : "valid"
        var fields: [String: String] = [:]
        var unreadable: [String] = []
        for token in parts.dropFirst(2) {
            if let eq = token.firstIndex(of: "="), eq != token.startIndex {
                fields[String(token[..<eq])] = String(token[token.index(after: eq)...])
            } else {
                unreadable.append(token)
            }
        }
        let name = "line \(index + 1): \(parts.count > 1 ? parts.dropFirst().joined(separator: " ") : "valid")"
        if !unreadable.isEmpty {
            outcomes.append(Outcome(name: name, input: cnp, passed: false,
                                    details: "cannot read \"\(unreadable.joined(separator: " "))\", use key=value"))
            continue
        }
        outcomes.append(runCase(name, cnp, expected, fields, reference))
    }
    if outcomes.isEmpty {
        print("No tests to run.")
        return 0
    }
    print("Your tests from \(URL(fileURLWithPath: path).lastPathComponent) (reference date \(reference))\n")
    return report(outcomes, verbose: verbose)
}

func testStress(_ count: Int, seed: UInt64?) -> Int32 {
    let reference = CnpDate.today()
    var rng = SplitMix64(seed: seed ?? UInt64.random(in: 0...UInt64.max))
    // Sectors 7 and 8 only exist for births before 1979, so they are left out here.
    let codes = Cnp.counties.map(\.code).filter { $0 != "47" && $0 != "48" }
    var failures: [Outcome] = []
    let started = Date()
    for _ in 0..<count where failures.count < 20 {
        let sex: Sex = Bool.random(using: &rng) ? .male : .female
        let resident = Int.random(in: 0..<4, using: &rng) == 0
        let county = codes.randomElement(using: &rng)!
        let options = "sex=\(sex) resident=\(resident) county=\(county) age=18-80"
        let o = GenerateOptions(sex: sex, minAge: 18, maxAge: 80, county: county, resident: resident, referenceDate: reference)
        let cnp: String
        do {
            cnp = try Cnp.generate(o, using: &rng)
        } catch {
            failures.append(Outcome(name: options, input: "(none)", passed: false, details: "\(error)"))
            continue
        }
        var problems: [String]
        if let info = try? Cnp.parse(cnp, at: reference) {
            problems = compareFields(info, ["sex": sex.description, "resident": String(resident), "county": county])
            if !(18...80).contains(info.age) { problems.append("age \(info.age) outside 18-80") }
        } else {
            problems = [Cnp.validationError(cnp, at: reference)?.code ?? "?"]
        }
        if !problems.isEmpty {
            failures.append(Outcome(name: options, input: cnp, passed: false, details: problems.joined(separator: "; ")))
        }
    }
    if failures.isEmpty {
        let ms = Int(Date().timeIntervalSince(started) * 1000)
        print("PASS: \(count) generated CNPs, all valid and matching their options (\(ms) ms).")
        return 0
    }
    _ = report(failures, verbose: false)
    return 1
}

// ---- interactive menu --------------------------------------------------------------------

func ask(_ prompt: String, _ fallback: String = "") throws -> String {
    print(fallback.isEmpty ? "\(prompt): " : "\(prompt) [\(fallback)]: ", terminator: "")
    fflush(stdout)
    guard let line = readLine() else { throw EndOfInput() }
    let trimmed = line.trimmingCharacters(in: .whitespaces)
    return trimmed.isEmpty ? fallback : trimmed
}

func menu() -> Int32 {
    let labels = [
        "Validate & parse a CNP",
        "Generate CNPs",
        "Run the shared test vectors",
        "Run your own tests (my_tests.txt)",
        "Run the generator stress test",
    ]
    print("Romanian CNP Validator: Swift playground")
    do {
        while true {
            print("")
            for (i, label) in labels.enumerated() { print("  \(i + 1). \(label)") }
            print("  q. Quit\n")
            let choice = try ask("Choose").lowercased()
            if ["q", "quit", "exit"].contains(choice) { return 0 }
            guard let n = Int(choice), (1...labels.count).contains(n) else {
                print("Unknown choice.")
                continue
            }
            print("")
            switch n {
            case 1:
                check(try ask("CNP"), nil)
            case 2:
                var o = GenerateOptions()
                switch try ask("Sex (male/female, empty = any)") {
                case "male": o.sex = .male
                case "female": o.sex = .female
                default: break
                }
                o.minAge = Int(try ask("Minimum age", "0")) ?? 0
                o.maxAge = Int(try ask("Maximum age", "100")) ?? 100
                let county = try ask("County code (empty = any)")
                if !county.isEmpty { o.county = county }
                o.resident = try ask("Foreign resident? (y/n)", "n").hasPrefix("y")
                let count = Int(try ask("How many", "5")) ?? 5
                var rng = SplitMix64(seed: UInt64.random(in: 0...UInt64.max))
                do {
                    for _ in 0..<count { print(try Cnp.generate(o, using: &rng)) }
                } catch {
                    print("Error: \(error)")
                }
            case 3:
                _ = testVectors(verbose: true)
            case 4:
                _ = testMine(myTests, nil, verbose: true)
            default:
                _ = testStress(Int(try ask("How many", "10000")) ?? 10000, seed: nil)
            }
        }
    } catch {
        print("")
        return 130
    }
}

func usage() -> Int32 {
    print("""
        Usage (prefix with: swift run -c release cnp-playground):
          (no command)                                    interactive menu
          validate CNP [CNP ...] [--date=YYYY-MM-DD]
          generate [--sex=male|female] [--birth-date=YYYY-MM-DD]
                   [--min-age=N] [--max-age=N] [--county=JJ] [--resident] [--count=N] [--seed=N] [--date=YYYY-MM-DD]
          test vectors [-v]
          test mine [FILE] [--date=YYYY-MM-DD] [-v]
          test stress [--count=N] [--seed=N]
        """)
    return 2
}

// ---- entry point ---------------------------------------------------------------------------

func main() -> Int32 {
    var positional: [String] = []
    var opt: [String: String] = [:]
    for a in CommandLine.arguments.dropFirst() {
        if a.hasPrefix("--") {
            let body = a.dropFirst(2)
            if let eq = body.firstIndex(of: "=") {
                opt[String(body[..<eq])] = String(body[body.index(after: eq)...])
            } else {
                opt[String(body)] = "true"
            }
        } else if a == "-v" {
            opt["verbose"] = "true"
        } else {
            positional.append(a)
        }
    }
    let verbose = opt["verbose"] != nil
    var date: CnpDate?
    if let d = opt["date"] {
        guard let parsed = CnpDate(iso: d) else {
            print("Error: date must be a real date in YYYY-MM-DD format, got \"\(d)\"")
            return 1
        }
        date = parsed
    }
    guard let command = positional.first else { return menu() }
    switch command {
    case "validate":
        for cnp in positional.dropFirst() { check(cnp, date) }
        return 0
    case "generate":
        var o = GenerateOptions(referenceDate: date)
        if opt["sex"] == "male" { o.sex = .male }
        if opt["sex"] == "female" { o.sex = .female }
        if let b = opt["birth-date"] {
            guard let parsed = CnpDate(iso: b) else {
                print("Error: date must be a real date in YYYY-MM-DD format, got \"\(b)\"")
                return 1
            }
            o.birthDate = parsed
        }
        o.minAge = opt["min-age"].flatMap { Int($0) } ?? 0
        o.maxAge = opt["max-age"].flatMap { Int($0) } ?? 100
        o.county = opt["county"]
        o.resident = opt["resident"] != nil
        var rng = SplitMix64(seed: opt["seed"].flatMap { UInt64($0) } ?? UInt64.random(in: 0...UInt64.max))
        do {
            for _ in 0..<(opt["count"].flatMap { Int($0) } ?? 1) { print(try Cnp.generate(o, using: &rng)) }
        } catch {
            print("Error: \(error)")
            return 1
        }
        return 0
    case "test" where positional.count >= 2:
        switch positional[1] {
        case "vectors": return testVectors(verbose: verbose)
        case "mine": return testMine(positional.count > 2 ? positional[2] : myTests, date, verbose: verbose)
        case "stress":
            return testStress(opt["count"].flatMap { Int($0) } ?? 10000, seed: opt["seed"].flatMap { UInt64($0) })
        default: return usage()
        }
    default:
        return usage()
    }
}

exit(main())
