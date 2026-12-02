//! Terminal playground for the Rust package. Uses the local source in packages/rust.
//!
//! ```text
//! cargo run -q --manifest-path examples/rust/Cargo.toml                                 interactive menu
//! cargo run -q --manifest-path examples/rust/Cargo.toml -- validate 1900101120013
//! cargo run -q --manifest-path examples/rust/Cargo.toml -- generate --sex=female --min-age=18 --max-age=30 --count=5 --seed=42
//! cargo run -q --manifest-path examples/rust/Cargo.toml -- test vectors
//! cargo run -q --manifest-path examples/rust/Cargo.toml -- test mine                    # runs examples/rust/my_tests.txt
//! cargo run -q --manifest-path examples/rust/Cargo.toml -- test stress --count=20000
//! ```
//!
//! The test commands exit with code 1 when a test fails.

// The shared test vectors, generated from spec/test-vectors.json for the crate's own tests.
#[path = "../../packages/rust/tests/common/vectors.rs"]
mod vectors;

use std::collections::{BTreeMap, HashMap};
use std::io::{self, BufRead, Write};
use std::path::PathBuf;
use std::process::ExitCode;
use std::time::Instant;

use romanian_cnp_validator::{self as cnp, Date, Generator, Info, Sex};

struct Outcome {
    name: String,
    input: String,
    passed: bool,
    details: String,
}

fn main() -> ExitCode {
    let mut positional = Vec::new();
    let mut opt: HashMap<String, String> = HashMap::new();
    for a in std::env::args().skip(1) {
        if let Some(rest) = a.strip_prefix("--") {
            let (k, v) = rest.split_once('=').unwrap_or((rest, "true"));
            opt.insert(k.to_string(), v.to_string());
        } else if a == "-v" {
            opt.insert("verbose".into(), "true".into());
        } else {
            positional.push(a);
        }
    }
    ExitCode::from(run(&positional, &opt))
}

fn run(args: &[String], opt: &HashMap<String, String>) -> u8 {
    let verbose = opt.contains_key("verbose");
    let date = match opt.get("date").map(|d| Date::parse(d)).transpose() {
        Ok(d) => d,
        Err(e) => {
            println!("Error: {e}");
            return 1;
        }
    };
    let num = |key: &str, fallback: i64| opt.get(key).and_then(|v| v.parse().ok()).unwrap_or(fallback);
    match args.first().map(String::as_str) {
        None => menu(),
        Some("validate") => {
            for c in &args[1..] {
                check(c, date);
            }
            0
        }
        Some("generate") => {
            let mut g = Generator::new().age_range(num("min-age", 0) as i32, num("max-age", 100) as i32);
            match opt.get("sex").map(String::as_str) {
                Some("male") => g = g.sex(Sex::Male),
                Some("female") => g = g.sex(Sex::Female),
                _ => {}
            }
            if let Some(b) = opt.get("birth-date") {
                match Date::parse(b) {
                    Ok(d) => g = g.birth_date(d),
                    Err(e) => {
                        println!("Error: {e}");
                        return 1;
                    }
                }
            }
            if let Some(c) = opt.get("county") {
                g = g.county(c);
            }
            if opt.contains_key("resident") {
                g = g.resident();
            }
            if let Some(d) = date {
                g = g.reference_date(d);
            }
            if opt.contains_key("seed") {
                g = g.seed(num("seed", 0) as u64);
            }
            for _ in 0..num("count", 1) {
                match g.generate() {
                    Ok(c) => println!("{c}"),
                    Err(e) => {
                        println!("Error: {e}");
                        return 1;
                    }
                }
            }
            0
        }
        Some("test") => match args.get(1).map(String::as_str) {
            Some("vectors") => test_vectors(verbose),
            Some("mine") => {
                let path = args.get(2).map(PathBuf::from).unwrap_or_else(|| root().join("examples/rust/my_tests.txt"));
                test_mine(&path, date, verbose)
            }
            Some("stress") => test_stress(num("count", 10000), opt.get("seed").and_then(|s| s.parse().ok())),
            _ => usage(),
        },
        _ => usage(),
    }
}

// ---- helpers ------------------------------------------------------------------------

fn root() -> PathBuf {
    let here = std::env::current_dir().unwrap_or_default();
    here.ancestors().find(|d| d.join("spec/test-vectors.json").exists()).map(PathBuf::from).unwrap_or(here)
}

fn check(c: &str, date: Option<Date>) {
    match cnp::parse_at(c, date.unwrap_or_else(Date::today_utc)) {
        Err(e) => println!("{c}: INVALID ({}) {}", e.code(), e.message()),
        Ok(i) => {
            println!("{c}: VALID");
            let county = format!(
                "{} - {} ({}, {})",
                i.county.code,
                i.county.name,
                i.county.iso3166_2.unwrap_or("no ISO code"),
                i.county.county_type
            );
            for (label, value) in [
                ("sex", i.sex.to_string()),
                ("birth date", i.birth_date.to_string()),
                ("age", i.age.to_string()),
                ("century inferred", i.century_inferred.to_string()),
                ("resident", i.resident.to_string()),
                ("county", county),
                ("sequence", format!("{:03}", i.sequence)),
                ("control digit", i.control_digit.to_string()),
            ] {
                println!("  {label:<17} {value}");
            }
        }
    }
}

fn compare_fields(info: &Info, expected: &BTreeMap<String, String>) -> Vec<String> {
    let actual: HashMap<&str, String> = HashMap::from([
        ("sex", info.sex.to_string()),
        ("birthDate", info.birth_date.to_string()),
        ("age", info.age.to_string()),
        ("county", info.county.code.to_string()),
        ("countyCode", info.county.code.to_string()),
        ("resident", info.resident.to_string()),
        ("centuryInferred", info.century_inferred.to_string()),
        ("sequence", info.sequence.to_string()),
    ]);
    let alias = |k: &str| match k {
        "birth_date" => "birthDate".to_string(),
        "century_inferred" => "centuryInferred".to_string(),
        "county_code" => "countyCode".to_string(),
        other => other.to_string(),
    };
    let mut problems = Vec::new();
    for (raw, value) in expected {
        let key = alias(raw);
        match actual.get(key.as_str()) {
            None => problems.push(format!("{key}: unknown field")),
            Some(got) if got != value && *got != value.to_lowercase() => {
                problems.push(format!("{key}: expected {value}, got {got}"))
            }
            _ => {}
        }
    }
    problems
}

fn run_case(name: String, c: &str, expected: &str, fields: &BTreeMap<String, String>, reference: Date) -> Outcome {
    let make = |passed: bool, details: String| Outcome { name: name.clone(), input: c.to_string(), passed, details };
    match (cnp::parse_at(c, reference), expected) {
        (Ok(info), "valid") => {
            let problems = compare_fields(&info, fields);
            make(problems.is_empty(), problems.join("; "))
        }
        (Err(e), "valid") => make(false, format!("expected valid, got {}", e.code())),
        (Ok(_), _) => make(false, format!("expected {expected}, but the CNP is valid")),
        (Err(e), _) if e.code() == expected => make(true, String::new()),
        (Err(e), _) => make(false, format!("expected {expected}, got {}", e.code())),
    }
}

fn report(outcomes: &[Outcome], verbose: bool) -> u8 {
    let mut shown = false;
    for o in outcomes.iter().filter(|o| verbose || !o.passed) {
        shown = true;
        println!("{}  {:<15} {}", if o.passed { "PASS" } else { "FAIL" }, o.input, o.name);
        if !o.details.is_empty() {
            println!("      {}", o.details);
        }
    }
    if shown {
        println!();
    }
    let failed = outcomes.iter().filter(|o| !o.passed).count();
    if failed > 0 {
        println!("FAIL: {failed} of {} tests failed.", outcomes.len());
        return 1;
    }
    println!("PASS: all {} tests passed.", outcomes.len());
    0
}

// ---- tests ---------------------------------------------------------------------------------

fn test_vectors(verbose: bool) -> u8 {
    let reference = vectors::REFERENCE_DATE;
    let mut outcomes = Vec::new();
    for v in vectors::VALID {
        let fields = BTreeMap::from([
            ("sex".to_string(), v.sex.to_string()),
            ("birthDate".to_string(), v.birth_date.to_string()),
            ("centuryInferred".to_string(), v.century_inferred.to_string()),
            ("resident".to_string(), v.resident.to_string()),
            ("countyCode".to_string(), v.county_code.to_string()),
            ("sequence".to_string(), v.sequence.to_string()),
        ]);
        outcomes.push(run_case(v.description.to_string(), v.cnp, "valid", &fields, reference));
    }
    for v in vectors::INVALID {
        let mut o = run_case(format!("{} ({})", v.description, v.error), v.cnp, v.error, &BTreeMap::new(), reference);
        o.input = format!("'{}'", v.cnp);
        outcomes.push(o);
    }
    println!("Shared test vectors (reference date {reference})\n");
    report(&outcomes, verbose)
}

fn test_mine(path: &std::path::Path, date: Option<Date>, verbose: bool) -> u8 {
    let Ok(text) = std::fs::read_to_string(path) else {
        println!("{} not found.", path.display());
        return 1;
    };
    let reference = date.unwrap_or_else(Date::today_utc);
    let mut outcomes = Vec::new();
    for (index, line) in text.lines().enumerate() {
        let parts: Vec<&str> = line.split_whitespace().collect();
        if parts.is_empty() || parts[0].starts_with('#') {
            continue;
        }
        let expected = parts.get(1).copied().unwrap_or("valid");
        let mut fields = BTreeMap::new();
        let mut unreadable = Vec::new();
        for token in parts.iter().skip(2) {
            match token.split_once('=') {
                Some((k, v)) if !k.is_empty() => {
                    fields.insert(k.to_string(), v.to_string());
                }
                _ => unreadable.push(*token),
            }
        }
        let label = if parts.len() > 1 { parts[1..].join(" ") } else { "valid".to_string() };
        let name = format!("line {}: {label}", index + 1);
        if !unreadable.is_empty() {
            outcomes.push(Outcome {
                name,
                input: parts[0].to_string(),
                passed: false,
                details: format!("cannot read \"{}\", use key=value", unreadable.join(" ")),
            });
            continue;
        }
        outcomes.push(run_case(name, parts[0], expected, &fields, reference));
    }
    if outcomes.is_empty() {
        println!("No tests to run.");
        return 0;
    }
    let file = path.file_name().map(|f| f.to_string_lossy().to_string()).unwrap_or_default();
    println!("Your tests from {file} (reference date {reference})\n");
    report(&outcomes, verbose)
}

/// SplitMix64: a tiny random source for picking the options of each stress case.
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    fn below(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
}

fn test_stress(count: i64, seed: Option<u64>) -> u8 {
    let reference = Date::today_utc();
    let clock = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_nanos() as u64);
    let mut rng = Rng(seed.unwrap_or_else(|| clock.unwrap_or(0)));
    // Sectors 7 and 8 only exist for births before 1979, so they are left out here.
    let codes: Vec<&str> = cnp::counties().iter().map(|c| c.code).filter(|c| *c != "47" && *c != "48").collect();
    let mut failures = Vec::new();
    let started = Instant::now();
    for _ in 0..count {
        if failures.len() >= 20 {
            break;
        }
        let sex = if rng.below(2) == 0 { Sex::Male } else { Sex::Female };
        let resident = rng.below(4) == 0;
        let county = codes[rng.below(codes.len())];
        let options = format!("sex={sex} resident={resident} county={county} age=18-80");
        let mut g =
            Generator::new().seed(rng.next()).reference_date(reference).sex(sex).county(county).age_range(18, 80);
        if resident {
            g = g.resident();
        }
        let c = match g.generate() {
            Ok(c) => c,
            Err(e) => {
                failures.push(Outcome { name: options, input: "(none)".into(), passed: false, details: e.to_string() });
                continue;
            }
        };
        let problems = match cnp::parse_at(&c, reference) {
            Err(e) => vec![e.code().to_string()],
            Ok(info) => {
                let expected = BTreeMap::from([
                    ("sex".to_string(), sex.to_string()),
                    ("resident".to_string(), resident.to_string()),
                    ("county".to_string(), county.to_string()),
                ]);
                let mut p = compare_fields(&info, &expected);
                if !(18..=80).contains(&info.age) {
                    p.push(format!("age {} outside 18-80", info.age));
                }
                p
            }
        };
        if !problems.is_empty() {
            failures.push(Outcome { name: options, input: c, passed: false, details: problems.join("; ") });
        }
    }
    if failures.is_empty() {
        println!(
            "PASS: {count} generated CNPs, all valid and matching their options ({} ms).",
            started.elapsed().as_millis()
        );
        return 0;
    }
    report(&failures, false);
    1
}

// ---- interactive menu ------------------------------------------------------------------------

fn ask(prompt: &str, fallback: &str) -> Option<String> {
    if fallback.is_empty() {
        print!("{prompt}: ");
    } else {
        print!("{prompt} [{fallback}]: ");
    }
    io::stdout().flush().ok();
    let mut line = String::new();
    if io::stdin().lock().read_line(&mut line).ok()? == 0 {
        return None;
    }
    let line = line.trim();
    Some(if line.is_empty() { fallback.to_string() } else { line.to_string() })
}

fn menu() -> u8 {
    let labels = [
        "Validate & parse a CNP",
        "Generate CNPs",
        "Run the shared test vectors",
        "Run your own tests (my_tests.txt)",
        "Run the generator stress test",
    ];
    println!("Romanian CNP Validator: Rust playground");
    loop {
        println!();
        for (i, label) in labels.iter().enumerate() {
            println!("  {}. {label}", i + 1);
        }
        println!("  q. Quit\n");
        let Some(choice) = ask("Choose", "") else {
            println!();
            return 130;
        };
        match choice.to_lowercase().as_str() {
            "q" | "quit" | "exit" => return 0,
            "1" => match ask("CNP", "") {
                Some(c) => {
                    println!();
                    check(&c, None);
                }
                None => return 130,
            },
            "2" => {
                let mut g = Generator::new();
                let answers: Option<Vec<String>> = [
                    ("Sex (male/female, empty = any)", ""),
                    ("Minimum age", "0"),
                    ("Maximum age", "100"),
                    ("County code (empty = any)", ""),
                    ("Foreign resident? (y/n)", "n"),
                    ("How many", "5"),
                ]
                .iter()
                .map(|(p, f)| ask(p, f))
                .collect();
                let Some(a) = answers else { return 130 };
                match a[0].as_str() {
                    "male" => g = g.sex(Sex::Male),
                    "female" => g = g.sex(Sex::Female),
                    _ => {}
                }
                g = g.age_range(a[1].parse().unwrap_or(0), a[2].parse().unwrap_or(100));
                if !a[3].is_empty() {
                    g = g.county(&a[3]);
                }
                if a[4].starts_with('y') {
                    g = g.resident();
                }
                println!();
                for _ in 0..a[5].parse().unwrap_or(5) {
                    match g.generate() {
                        Ok(c) => println!("{c}"),
                        Err(e) => {
                            println!("Error: {e}");
                            break;
                        }
                    }
                }
            }
            "3" => {
                println!();
                test_vectors(true);
            }
            "4" => {
                println!();
                test_mine(&root().join("examples/rust/my_tests.txt"), None, true);
            }
            "5" => match ask("How many", "10000") {
                Some(n) => {
                    println!();
                    test_stress(n.parse().unwrap_or(10000), None);
                }
                None => return 130,
            },
            _ => println!("Unknown choice."),
        }
    }
}

fn usage() -> u8 {
    print!(
        "Usage (prefix with: cargo run -q --manifest-path examples/rust/Cargo.toml --):
  (no command)                                    interactive menu
  validate CNP [CNP ...] [--date=YYYY-MM-DD]
  generate [--sex=male|female] [--birth-date=YYYY-MM-DD]
           [--min-age=N] [--max-age=N] [--county=JJ] [--resident] [--count=N] [--seed=N] [--date=YYYY-MM-DD]
  test vectors [-v]
  test mine [FILE] [--date=YYYY-MM-DD] [-v]
  test stress [--count=N] [--seed=N]
"
    );
    2
}
