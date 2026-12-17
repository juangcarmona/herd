use super::*;
use std::io::Cursor;

#[test]
fn parses_finite_nonnegative_loads() {
    let input = "0.10 1.25 2.50 1/2 99\n";
    assert_eq!(parse_load(input), Some(0.10));
    assert_eq!(parse_load_n(input, 1), Some(1.25));
    assert_eq!(parse_load_n(input, 2), Some(2.5));
    assert_eq!(parse_load("NaN 0 0"), None);
    assert_eq!(parse_load("-1 0 0"), None);
    assert_eq!(parse_load("inf 0 0"), None);
    assert_eq!(parse_load(""), None);
}

#[test]
fn parses_required_memory_fields_and_rejects_bad_values() {
    let input = "MemTotal: 100 kB\nMemAvailable: 70 kB\n";
    assert_eq!(parse_memory(input, "MemTotal:"), Some(100));
    assert_eq!(parse_memory(input, "MemAvailable:"), Some(70));
    assert_eq!(parse_memory("MemTotal: -2 kB", "MemTotal:"), None);
    assert_eq!(parse_memory("MemTotal: 2 MB", "MemTotal:"), None);
    assert_eq!(parse_memory("MemTotal: 2 kB\nMemTotal: 3 kB", "MemTotal:"), None);
    assert_eq!(parse_memory("", "MemTotal:"), None);
}

#[test]
fn host_parser_enforces_complete_load_and_memory_bounds() {
    let memory = "MemTotal: 100 kB\nMemAvailable: 70 kB\n";
    assert!(parse_host("0 1 2", memory).is_some());
    assert!(parse_host("0", memory).is_none());
    assert!(parse_host("0 1", memory).is_none());
    assert!(parse_host("0 1 2", "MemTotal: 0 kB\nMemAvailable: 0 kB\n").is_none());
    assert!(parse_host("0 1 2", "MemTotal: 10 kB\nMemAvailable: 11 kB\n").is_none());
}

#[test]
fn bounded_proc_reader_rejects_oversize_and_invalid_utf8() {
    assert_eq!(read_bounded(Cursor::new(b"valid")), Ok("valid".to_owned()));
    assert!(read_bounded(Cursor::new(vec![b'x'; MAX_PROC_BYTES + 1])).is_err());
    assert!(read_bounded(Cursor::new(vec![0xff])).is_err());
}

#[test]
fn rejects_missing_duplicate_and_removed_arguments() {
    assert!(parse_args(Vec::<String>::new().into_iter()).is_err());
    assert!(parse_args(["--once", "--once"].map(str::to_string).into_iter()).is_err());
    assert!(parse_args(["--once", "--sonarqube"].map(str::to_string).into_iter()).is_err());
    assert!(parse_args(["--once", "--other"].map(str::to_string).into_iter()).is_err());
}
