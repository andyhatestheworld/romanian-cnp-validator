//! Cross-check runner for the Rust package. See ../run.sh.
//!
//! ```text
//! run_rust validate CORPUS_FILE YYYY-MM-DD
//! run_rust generate COUNT YYYY-MM-DD
//! ```

use std::fmt::Write as _;
use std::io::Write as _;

use romanian_cnp_validator::{self as cnp, Date, Generator, Sex};

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let (mode, arg) = (args[1].as_str(), args[2].as_str());
    let reference = Date::parse(&args[3]).expect("reference date");
    let mut out = String::new();

    if mode == "validate" {
        let text = std::fs::read_to_string(arg).expect("corpus file");
        let lines: Vec<&str> = text.split('\n').collect();
        for c in &lines[..lines.len() - 1] {
            match cnp::parse_at(c, reference) {
                Err(e) => writeln!(out, "{c}|{}", e.code()).unwrap(),
                Ok(i) => writeln!(
                    out,
                    "{c}|OK|{}|{}|{}|{}|{}|{}|{}|{}",
                    i.sex,
                    i.birth_date,
                    i.age,
                    u8::from(i.century_inferred),
                    u8::from(i.resident),
                    i.county.code,
                    i.sequence,
                    i.control_digit
                )
                .unwrap(),
            }
        }
    } else {
        let codes: Vec<&str> = cnp::counties().iter().map(|c| c.code).collect();
        let count: usize = arg.parse().expect("count");
        let mut seed: u64 = 8;
        for k in 0..count {
            seed = seed.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1);
            let sex = if k % 2 == 1 { Sex::Female } else { Sex::Male };
            let min_age = (k % 40) as i32;
            let mut g = Generator::new()
                .seed(seed)
                .sex(sex)
                .age_range(min_age, min_age + 5 + (k % 90) as i32)
                .reference_date(reference);
            if k % 5 == 0 {
                g = g.county(codes[k % codes.len()]);
            }
            if k % 3 == 0 {
                g = g.resident();
            }
            if let Ok(c) = g.generate() {
                writeln!(out, "{c}").unwrap();
            } // else: a combination that cannot exist (e.g. sector 47 for a 20-year-old)
        }
    }
    std::io::stdout().write_all(out.as_bytes()).unwrap();
}
