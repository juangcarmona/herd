use serde::{Deserialize, Serialize};
use std::{collections::HashMap, ffi::CString, fs, time::{Duration, SystemTime, UNIX_EPOCH}};

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct HostResources {
    load1: f64,
    load5: f64,
    load15: f64,
    memory_total_kib: u64,
    memory_available_kib: u64,
    cpu_usage_percent: Option<f64>,
    root_disk_total_bytes: Option<u64>,
    root_disk_available_bytes: Option<u64>,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
struct Projection {
    node: String,
    runtimes: Vec<RuntimeEvidence>,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
struct RuntimeEvidence {
    service_id: String,
    instance_id: String,
    node: String,
    runtime_kind: String,
    runtime_id: Option<String>,
    state: String,
    evidence_source: String,
    observed_at_ms: Option<i64>,
    freshness_seconds: u32,
}

#[derive(Debug, Serialize, PartialEq)]
#[serde(rename_all = "camelCase")]
pub struct RuntimeObservation {
    service_id: Option<String>,
    instance_id: String,
    node: String,
    runtime_kind: String,
    runtime_id: Option<String>,
    state: String,
    evidence_source: String,
    observed_at_ms: Option<i64>,
    freshness_seconds: i32,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Sample {
    sampled_at_ms: i64,
    resources: HostResources,
    runtimes: Vec<RuntimeObservation>,
}

pub fn sample(node: &str, instances: &[String], projection_path: &std::path::Path) -> Result<Sample, String> {
    let now = now_ms()?;
    let load = super::read_bounded(fs::File::open("/proc/loadavg").map_err(|_| "host load unavailable")?)
        .map_err(|_| "host load invalid")?;
    let memory = super::read_bounded(fs::File::open("/proc/meminfo").map_err(|_| "host memory unavailable")?)
        .map_err(|_| "host memory invalid")?;
    let host = super::parse_host(&load, &memory).ok_or("host sample invalid")?;
    let disk = root_disk();
    let resources = HostResources {
        load1: host.load1, load5: host.load5, load15: host.load15,
        memory_total_kib: host.memory_total_kib, memory_available_kib: host.memory_available_kib,
        cpu_usage_percent: cpu_usage(),
        root_disk_total_bytes: disk.map(|value| value.0),
        root_disk_available_bytes: disk.map(|value| value.1),
    };
    let runtimes = runtime_observations(node, instances, projection_path, now);
    Ok(Sample { sampled_at_ms: now, resources, runtimes })
}

fn runtime_observations(node: &str, selected: &[String], path: &std::path::Path, now: i64) -> Vec<RuntimeObservation> {
    let projected = super::config::read_protected(path, 32768, false)
        .ok().and_then(|bytes| serde_json::from_slice::<Projection>(&bytes).ok())
        .filter(|projection| projection.node == node && projection.runtimes.len() <= 32)
        .map(|projection| validate_projection(projection, node, now));
    let by_instance: HashMap<String, RuntimeEvidence> = projected.unwrap_or_default().into_iter()
        .map(|entry| (entry.instance_id.clone(), entry)).collect();
    selected.iter().map(|id| match by_instance.get(id) {
        Some(entry) if entry.state != "unknown" && entry.runtime_kind != "unknown" => RuntimeObservation {
            service_id: Some(entry.service_id.clone()), instance_id: id.clone(), node: node.to_owned(),
            runtime_kind: entry.runtime_kind.clone(), runtime_id: entry.runtime_id.clone(), state: entry.state.clone(),
            evidence_source: entry.evidence_source.clone(), observed_at_ms: entry.observed_at_ms,
            freshness_seconds: entry.freshness_seconds as i32,
        },
        _ => unknown_runtime(node, id),
    }).collect()
}

fn validate_projection(projection: Projection, node: &str, now: i64) -> Vec<RuntimeEvidence> {
    let mut counts = std::collections::HashMap::<String, usize>::new();
    for item in &projection.runtimes { *counts.entry(item.instance_id.clone()).or_default() += 1; }
    projection.runtimes.into_iter().filter(|item| {
        if counts.get(&item.instance_id).copied() != Some(1) { return false; }
        let fresh_time = item.observed_at_ms.is_some_and(|at| at <= now + 1000
            && now - at <= i64::from(item.freshness_seconds) * 1000);
        let valid_kind = matches!(item.runtime_kind.as_str(), "container" | "systemd" | "process" | "unknown");
        let valid_state = matches!(item.state.as_str(), "active" | "inactive" | "failed" | "unknown");
        item.node == node && super::config::validate_agent_id(&item.service_id).is_ok()
            && super::config::validate_agent_id(&item.instance_id).is_ok()
            && !item.runtime_id.as_ref().is_some_and(|v| !super::config::safe_id(v)) && valid_kind && valid_state
            && item.evidence_source == "local-runtime-projection" && fresh_time
            && (1..=30).contains(&item.freshness_seconds)
    }).collect()
}

fn unknown_runtime(node: &str, id: &str) -> RuntimeObservation {
    RuntimeObservation { service_id: None, instance_id: id.to_owned(), node: node.to_owned(),
        runtime_kind: "unknown".into(), runtime_id: None, state: "unknown".into(),
        evidence_source: "unknown".into(), observed_at_ms: None, freshness_seconds: 30 }
}

fn now_ms() -> Result<i64, String> {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis() as i64).map_err(|_| "clock unavailable".into())
}

fn cpu_usage() -> Option<f64> {
    let first = cpu_counters()?;
    std::thread::sleep(Duration::from_millis(100));
    let second = cpu_counters()?;
    let total = second.0.checked_sub(first.0)?;
    let idle = second.1.checked_sub(first.1)?;
    (total > 0 && idle <= total).then_some((100.0 * (total - idle) as f64 / total as f64).clamp(0.0, 100.0))
}

fn cpu_counters() -> Option<(u64, u64)> {
    let line = super::read_bounded(fs::File::open("/proc/stat").ok()?).ok()?.lines().next()?.to_owned();
    if line.len() > 1024 { return None; }
    let mut values = line.split_whitespace();
    if values.next()? != "cpu" { return None; }
    let counters: Vec<u64> = values.map(str::parse).collect::<Result<_, _>>().ok()?;
    if counters.len() < 4 { return None; }
    let total = counters.iter().take(8).try_fold(0_u64, |sum, value| sum.checked_add(*value))?;
    let idle = counters[3].checked_add(counters.get(4).copied().unwrap_or(0))?;
    Some((total, idle))
}

fn root_disk() -> Option<(u64, u64)> {
    let path = CString::new("/").ok()?;
    let mut stats = unsafe { std::mem::zeroed::<libc::statvfs>() };
    if unsafe { libc::statvfs(path.as_ptr(), &mut stats) } != 0 { return None; }
    let total = (stats.f_blocks as u128).checked_mul(stats.f_frsize as u128)?;
    let available = (stats.f_bavail as u128).checked_mul(stats.f_frsize as u128)?;
    let total = u64::try_from(total).ok()?;
    let available = u64::try_from(available).ok()?;
    (total > 0 && available <= total).then_some((total, available))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn stale_and_future_projection_evidence_becomes_unknown() {
        let now = 100_000;
        for observed in [Some(68_999), Some(101_001), None] {
            let projection = Projection { node: "node-home".into(), runtimes: vec![RuntimeEvidence {
                service_id: "api".into(), instance_id: "api-1".into(), node: "node-home".into(), runtime_kind: "systemd".into(),
                runtime_id: Some("api.service".into()), state: "active".into(), evidence_source: "local-runtime-projection".into(),
                observed_at_ms: observed, freshness_seconds: 10,
            }]};
            assert!(validate_projection(projection, "node-home", now).is_empty());
        }
    }

    #[test]
    fn selected_instances_keep_projection_times_and_unselected_are_omitted() {
        let now = 100_000;
        let projection = Projection { node: "node-home".into(), runtimes: vec![RuntimeEvidence {
            service_id: "api".into(), instance_id: "api-1".into(), node: "node-home".into(), runtime_kind: "systemd".into(),
            runtime_id: Some("api.service".into()), state: "active".into(), evidence_source: "local-runtime-projection".into(),
            observed_at_ms: Some(now - 5_000), freshness_seconds: 10,
        }]};
        assert_eq!(validate_projection(projection.clone(), "node-home", now).len(), 1);
        assert_eq!(projection.runtimes[0].observed_at_ms, Some(now - 5_000));
    }
}
