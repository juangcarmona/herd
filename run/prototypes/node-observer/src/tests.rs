use super::*;
use std::{
    io::{Cursor, Write},
    net::TcpListener,
    thread,
};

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
fn rejects_missing_or_duplicate_arguments() {
    assert!(parse_args(Vec::<String>::new().into_iter()).is_err());
    assert!(parse_args(["--once", "--once"].map(str::to_string).into_iter()).is_err());
    assert!(parse_args(["--once", "--sonarqube", "--sonarqube"].map(str::to_string).into_iter()).is_err());
    assert!(parse_args(["--once", "--other"].map(str::to_string).into_iter()).is_err());
    assert_eq!(parse_args(["--once", "--sonarqube"].map(str::to_string).into_iter()), Ok(true));
}

#[test]
fn sonarqube_projects_only_status_and_version() {
    let result = with_response(
        200,
        r#"{"status":"UP","version":"10.7.0","id":"private-id","secret":"hidden"}"#,
        false,
    );
    let (status, version) = result.unwrap();
    assert!(matches!(status, ServiceStatus::Up));
    assert_eq!(version, "10.7.0");
    let projected = serde_json::to_string(&SonarSample {
        status,
        version: Some(version),
        reason: None,
    })
    .unwrap();
    assert!(projected.contains("10.7.0"));
    assert!(!projected.contains("private-id"));
    assert!(!projected.contains("hidden"));
    assert_eq!(serde_json::to_string(&ServiceStatus::DbMigrationNeeded).unwrap(), "\"DB_MIGRATION_NEEDED\"");
}

#[test]
fn non_200_and_redirect_are_not_accepted() {
    assert_eq!(with_response(503, "private upstream error", false).unwrap_err(), "http_status");
    assert_eq!(with_response(302, "", false).unwrap_err(), "http_status");
}

#[test]
fn malformed_unknown_missing_and_duplicate_fields_are_unknown() {
    assert_eq!(with_response(200, "{", false).unwrap_err(), "invalid_response");
    assert_eq!(with_response(200, r#"{"status":"GREEN","version":"1"}"#, false).unwrap_err(), "unknown_status");
    assert_eq!(with_response(200, r#"{"version":"1"}"#, false).unwrap_err(), "invalid_response");
    assert_eq!(with_response(200, r#"{"status":"UP","status":"DOWN","version":"1"}"#, false).unwrap_err(), "invalid_response");
    assert_eq!(with_response(200, r#"{"status":"UP","version":"1","version":"2"}"#, false).unwrap_err(), "invalid_response");
}

#[test]
fn oversized_response_is_rejected() {
    let body = format!("{}", "x".repeat(MAX_SONAR_BODY as usize + 1));
    assert_eq!(with_response(200, &body, false).unwrap_err(), "body_too_large");
}

#[test]
fn slow_body_hits_total_timeout() {
    assert_eq!(with_response(200, r#"{"status":"UP","version":"1"}"#, true).unwrap_err(), "request_timeout");
}


fn with_response(status: u16, body: &str, slow_body: bool) -> Result<(ServiceStatus, String), &'static str> {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let address = listener.local_addr().unwrap();
    let body = body.to_owned();
    let server = thread::spawn(move || {
        let (mut stream, _) = listener.accept().unwrap();
        stream.set_read_timeout(Some(Duration::from_secs(2))).unwrap();
        let mut request = [0; 1024];
        let _ = stream.read(&mut request);
        let reason = if status == 200 { "OK" } else { "Found" };
        let location = if status == 302 { "Location: http://127.0.0.1:9/\r\n" } else { "" };
        write!(stream, "HTTP/1.1 {status} {reason}\r\n{location}Content-Length: {}\r\nConnection: close\r\n\r\n", body.len()).unwrap();
        stream.flush().unwrap();
        if slow_body {
            thread::sleep(Duration::from_millis(2200));
        }
        let _ = stream.write_all(body.as_bytes());
    });
    let result = fetch_sonarqube_at(&format!("http://{address}/api/system/status"));
    server.join().unwrap();
    result
}
