// AUTO-GENERATED from spec/test-vectors.json by scripts/generate.py. Do not edit by hand.
//! Runs the shared test vectors (spec/test-vectors.json), one test per case.
#![allow(missing_docs)]

mod common;

use common::vectors::{Invalid, Valid, INVALID, REFERENCE_DATE, VALID};
use romanian_cnp_validator as cnp;

#[rustfmt::skip]
fn check_valid(v: &Valid) {
    assert_eq!(cnp::validate_at(v.cnp, REFERENCE_DATE), Ok(()), "{}", v.description);
    assert!(cnp::is_valid_at(v.cnp, REFERENCE_DATE));
    let i = cnp::parse_at(v.cnp, REFERENCE_DATE).unwrap();
    assert_eq!(
        (i.sex, i.birth_date, i.century_inferred, i.resident, i.county.code, i.sequence),
        (v.sex, v.birth_date, v.century_inferred, v.resident, v.county_code, v.sequence),
        "{}",
        v.description
    );
}

#[rustfmt::skip]
fn check_invalid(v: &Invalid) {
    let err = cnp::validate_at(v.cnp, REFERENCE_DATE).expect_err(v.description);
    assert_eq!(err.code(), v.error, "{}", v.description);
    assert!(!cnp::is_valid_at(v.cnp, REFERENCE_DATE));
    assert!(cnp::parse_at(v.cnp, REFERENCE_DATE).is_err());
}

#[test]
fn valid_00() {
    check_valid(&VALID[0]);
}

#[test]
fn valid_01() {
    check_valid(&VALID[1]);
}

#[test]
fn valid_02() {
    check_valid(&VALID[2]);
}

#[test]
fn valid_03() {
    check_valid(&VALID[3]);
}

#[test]
fn valid_04() {
    check_valid(&VALID[4]);
}

#[test]
fn valid_05() {
    check_valid(&VALID[5]);
}

#[test]
fn valid_06() {
    check_valid(&VALID[6]);
}

#[test]
fn valid_07() {
    check_valid(&VALID[7]);
}

#[test]
fn valid_08() {
    check_valid(&VALID[8]);
}

#[test]
fn valid_09() {
    check_valid(&VALID[9]);
}

#[test]
fn valid_10() {
    check_valid(&VALID[10]);
}

#[test]
fn valid_11() {
    check_valid(&VALID[11]);
}

#[test]
fn valid_12() {
    check_valid(&VALID[12]);
}

#[test]
fn valid_13() {
    check_valid(&VALID[13]);
}

#[test]
fn invalid_00() {
    check_invalid(&INVALID[0]);
}

#[test]
fn invalid_01() {
    check_invalid(&INVALID[1]);
}

#[test]
fn invalid_02() {
    check_invalid(&INVALID[2]);
}

#[test]
fn invalid_03() {
    check_invalid(&INVALID[3]);
}

#[test]
fn invalid_04() {
    check_invalid(&INVALID[4]);
}

#[test]
fn invalid_05() {
    check_invalid(&INVALID[5]);
}

#[test]
fn invalid_06() {
    check_invalid(&INVALID[6]);
}

#[test]
fn invalid_07() {
    check_invalid(&INVALID[7]);
}

#[test]
fn invalid_08() {
    check_invalid(&INVALID[8]);
}

#[test]
fn invalid_09() {
    check_invalid(&INVALID[9]);
}

#[test]
fn invalid_10() {
    check_invalid(&INVALID[10]);
}

#[test]
fn invalid_11() {
    check_invalid(&INVALID[11]);
}

#[test]
fn invalid_12() {
    check_invalid(&INVALID[12]);
}

#[test]
fn invalid_13() {
    check_invalid(&INVALID[13]);
}

#[test]
fn invalid_14() {
    check_invalid(&INVALID[14]);
}

#[test]
fn invalid_15() {
    check_invalid(&INVALID[15]);
}

#[test]
fn invalid_16() {
    check_invalid(&INVALID[16]);
}

#[test]
fn invalid_17() {
    check_invalid(&INVALID[17]);
}

#[test]
fn invalid_18() {
    check_invalid(&INVALID[18]);
}

#[test]
fn invalid_19() {
    check_invalid(&INVALID[19]);
}

#[test]
fn invalid_20() {
    check_invalid(&INVALID[20]);
}

#[test]
fn invalid_21() {
    check_invalid(&INVALID[21]);
}

#[test]
fn invalid_22() {
    check_invalid(&INVALID[22]);
}

#[test]
fn invalid_23() {
    check_invalid(&INVALID[23]);
}

#[test]
fn invalid_24() {
    check_invalid(&INVALID[24]);
}

#[test]
fn invalid_25() {
    check_invalid(&INVALID[25]);
}

#[test]
fn invalid_26() {
    check_invalid(&INVALID[26]);
}

#[test]
fn invalid_27() {
    check_invalid(&INVALID[27]);
}
