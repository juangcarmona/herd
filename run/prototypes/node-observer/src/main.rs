use serde::Serialize;
use std::{
    env,
    fs::File,
    io::Read,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

const MAX_PROC_BYTES: usize = 64 * 1024;
const MAX_SONAR_BODY: u64 = 16 * 1024;
const SONAR_URL: &str = "http://127.0.0.1:9000/api/system/status";

#[derive(Serialize)]
struct Output {
    #[serde(rename = "schemaVersion")]
    schema_version: &'static str,
    source: &'static str,
    #[serde(rename = "observedAtUnixMs")]
    observed_at_unix_ms: u128,
    host: HostSample,
    #[serde(skip_serializing_if = "Option::is_none")]
    sonarqube: Option<SonarSample>,
}

#[derive(Serialize)]
struct HostSample {
    load1: f64,
    load5: f64,
    load15: f64,
    memory_total_kib: u64,
    memory_available_kib: u64,
}

#[derive(Serialize)]
struct SonarSample {
    status: ServiceStatus,
    version: Option<String>,
    reason: Option<&'static str>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "UPPERCASE")]
enum ServiceStatus {
    Up,
    Down,
    Starting,
    Restarting,
    #[serde(rename = "DB_MIGRATION_NEEDED")]
    DbMigrationNeeded,
    #[serde(rename = "DB_MIGRATION_RUNNING")]
    DbMigrationRunning,
    Unknown,
}

fn main() {
    let sonar = match parse_args(env::args().skip(1)) {
        Ok(value) => value,
        Err(()) => {
            eprintln!("invalid arguments; use --once [--sonarqube]");
            std::process::exit(2);
        }
    };
    match sample(sonar) {
        Ok(output) => match serde_json::to_string(&output) {
            Ok(json) => println!("{json}"),
            Err(_) => {
                eprintln!("observer output error");
                std::process::exit(1);
            }
        },
        Err(()) => {
            eprintln!("host sample unavailable");
            std::process::exit(1);
        }
    }
}

fn parse_args(args: impl Iterator<Item = String>) -> Result<bool, ()> {
    let mut once = false;
    let mut sonar = false;
    for arg in args {
        match arg.as_str() {
            "--once" if !once => once = true,
            "--sonarqube" if !sonar => sonar = true,
            _ => return Err(()),
        }
    }
    if once { Ok(sonar) } else { Err(()) }
}

fn sample(sonar: bool) -> Result<Output, ()> {
    let load = read_proc("/proc/loadavg")?;
    let memory = read_proc("/proc/meminfo")?;
    let host = parse_host(&load, &memory).ok_or(())?;
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(|_| ())?
        .as_millis();
    Ok(Output {
        schema_version: "experimental-local-1",
        source: "local",
        observed_at_unix_ms: now,
        host,
        sonarqube: sonar.then(sonarqube_sample),
    })
}

fn read_proc(path: &str) -> Result<String, ()> {
    let file = File::open(path).map_err(|_| ())?;
    read_bounded(file)
}

fn read_bounded(reader: impl Read) -> Result<String, ()> {
    let mut bytes = Vec::new();
    reader
        .take((MAX_PROC_BYTES + 1) as u64)
        .read_to_end(&mut bytes)
        .map_err(|_| ())?;
    if bytes.len() > MAX_PROC_BYTES {
        return Err(());
    }
    String::from_utf8(bytes).map_err(|_| ())
}

fn parse_host(load: &str, memory: &str) -> Option<HostSample> {
    let total = parse_memory(memory, "MemTotal:")?;
    let available = parse_memory(memory, "MemAvailable:")?;
    if total == 0 || available > total {
        return None;
    }
    Some(HostSample {
        load1: parse_load(load)?,
        load5: parse_load_n(load, 1)?,
        load15: parse_load_n(load, 2)?,
        memory_total_kib: total,
        memory_available_kib: available,
    })
}

fn parse_load(text: &str) -> Option<f64> {
    parse_load_n(text, 0)
}

fn parse_load_n(text: &str, index: usize) -> Option<f64> {
    let value = text.split_whitespace().nth(index)?.parse::<f64>().ok()?;
    (value.is_finite() && value >= 0.0).then_some(value)
}

fn parse_memory(text: &str, key: &str) -> Option<u64> {
    let mut found = None;
    for line in text.lines() {
        let Some((name, value)) = line.split_once(':') else {
            continue;
        };
        if name == key.trim_end_matches(':') {
            if found.is_some() {
                return None;
            }
            let mut fields = value.split_whitespace();
            let number = fields.next()?.parse::<u64>().ok()?;
            if fields.next()? != "kB" || fields.next().is_some() {
                return None;
            }
            found = Some(number);
        }
    }
    found
}

#[derive(serde::Deserialize)]
struct SonarResponse {
    status: String,
    version: String,
}

fn sonarqube_sample() -> SonarSample {
    match fetch_sonarqube() {
        Ok((status, version)) => SonarSample {
            status,
            version: Some(version),
            reason: None,
        },
        Err(reason) => SonarSample {
            status: ServiceStatus::Unknown,
            version: None,
            reason: Some(reason),
        },
    }
}

fn fetch_sonarqube() -> Result<(ServiceStatus, String), &'static str> {
    fetch_sonarqube_at(SONAR_URL)
}

fn fetch_sonarqube_at(url: &str) -> Result<(ServiceStatus, String), &'static str> {
    let agent: ureq::Agent = ureq::Agent::config_builder()
        .timeout_global(Some(Duration::from_secs(2)))
        .max_response_header_size(8 * 1024)
        .max_redirects(0)
        .http_status_as_error(false)
        .proxy(None)
        .build()
        .into();
    let mut response = agent.get(url).call().map_err(|error| match error {
        ureq::Error::Timeout(_) => "request_timeout",
        _ => "request_failed",
    })?;
    if response.status() != 200 {
        return Err("http_status");
    }
    let mut body = Vec::new();
    response
        .body_mut()
        .with_config()
        .limit(MAX_SONAR_BODY + 1)
        .reader()
        .take(MAX_SONAR_BODY + 1)
        .read_to_end(&mut body)
        .map_err(|error| match ureq::Error::from(error) {
            ureq::Error::Timeout(_) => "request_timeout",
            ureq::Error::BodyExceedsLimit(_) => "body_too_large",
            _ => "invalid_response",
        })?;
    if body.len() as u64 > MAX_SONAR_BODY {
        return Err("body_too_large");
    }
    let upstream: SonarResponse = serde_json::from_slice(&body).map_err(|_| "invalid_response")?;
    if upstream.version.is_empty()
        || upstream.version.len() > 128
        || upstream.version.chars().any(char::is_control)
    {
        return Err("invalid_response");
    }
    let status = match upstream.status.as_str() {
        "UP" => ServiceStatus::Up,
        "DOWN" => ServiceStatus::Down,
        "STARTING" => ServiceStatus::Starting,
        "RESTARTING" => ServiceStatus::Restarting,
        "DB_MIGRATION_NEEDED" => ServiceStatus::DbMigrationNeeded,
        "DB_MIGRATION_RUNNING" => ServiceStatus::DbMigrationRunning,
        _ => return Err("unknown_status"),
    };
    Ok((status, upstream.version))
}

#[cfg(test)]
mod tests;
