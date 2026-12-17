#[test]
fn rejects_removed_service_flag_before_sampling() {
    let result = std::process::Command::new(env!("CARGO_BIN_EXE_herd-node-observer"))
        .args(["--once", "--sonarqube"])
        .output()
        .unwrap();
    assert_eq!(result.status.code(), Some(2));
    assert!(result.stdout.is_empty());
    assert_eq!(String::from_utf8_lossy(&result.stderr), "invalid arguments; use --once, --connect-once --config /absolute/path, or --connect --config /absolute/path\n");
}

#[test]
fn once_emits_one_local_host_json_object() {
    let result = std::process::Command::new(env!("CARGO_BIN_EXE_herd-node-observer"))
        .arg("--once")
        .output()
        .unwrap();
    assert!(result.status.success());
    assert!(result.stderr.is_empty());
    let output = String::from_utf8(result.stdout).unwrap();
    assert_eq!(output.lines().count(), 1);
    let json: serde_json::Value = serde_json::from_str(output.trim()).unwrap();
    assert_eq!(json["schemaVersion"], "experimental-local-2");
    assert_eq!(json["source"], "local");
    assert!(json["observedAtUnixMs"].as_u64().is_some());
    let host = &json["host"];
    for key in ["load1", "load5", "load15"] {
        let load = host[key].as_f64().unwrap();
        assert!(load.is_finite() && load >= 0.0);
    }
    let total = host["memory_total_kib"].as_u64().unwrap();
    let available = host["memory_available_kib"].as_u64().unwrap();
    assert!(total > 0);
    assert!(available <= total);
    assert_eq!(json.as_object().unwrap().keys().cloned().collect::<std::collections::BTreeSet<_>>(), ["host", "observedAtUnixMs", "schemaVersion", "source"].map(str::to_string).into());
}
