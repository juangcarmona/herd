use serde::Serialize;
mod connect;
mod config;
mod protocol;
mod runtime;
use std::{
    env,
    fs::File,
    io::Read,
    time::{SystemTime, UNIX_EPOCH},
};

const MAX_PROC_BYTES: usize = 64 * 1024;

#[derive(Serialize)]
struct Output {
    #[serde(rename = "schemaVersion")]
    schema_version: &'static str,
    source: &'static str,
    #[serde(rename = "observedAtUnixMs")]
    observed_at_unix_ms: u128,
    host: HostSample,
}

#[derive(Serialize)]
struct HostSample {
    load1: f64,
    load5: f64,
    load15: f64,
    memory_total_kib: u64,
    memory_available_kib: u64,
}

fn main() {
    match parse_args(env::args().skip(1)) {
        Ok(Mode::Local) => (),
        Ok(Mode::Connect(path)) => {
            if let Err(error) = connect::run(std::path::Path::new(&path)) {
                eprintln!("node observer failed: {error}");
                std::process::exit(1);
            }
            return;
        }
        Ok(Mode::Continuous(path)) => {
            connect::run_continuous(std::path::Path::new(&path));
            return;
        }
        Err(()) => {
            eprintln!("invalid arguments; use --once, --connect-once --config /absolute/path, or --connect --config /absolute/path");
            std::process::exit(2);
        }
    }
    match sample() {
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

enum Mode { Local, Connect(String), Continuous(String) }

fn parse_args(args: impl Iterator<Item = String>) -> Result<Mode, ()> {
    let args: Vec<String> = args.collect();
    match args.as_slice() {
        [once] if once == "--once" => Ok(Mode::Local),
        [connect, config, path] if connect == "--connect-once" && config == "--config"
            && std::path::Path::new(path).is_absolute() => Ok(Mode::Connect(path.clone())),
        [connect, config, path] if connect == "--connect" && config == "--config"
            && std::path::Path::new(path).is_absolute() => Ok(Mode::Continuous(path.clone())),
        _ => Err(()),
    }
}

fn sample() -> Result<Output, ()> {
    let load = read_proc("/proc/loadavg")?;
    let memory = read_proc("/proc/meminfo")?;
    let host = parse_host(&load, &memory).ok_or(())?;
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(|_| ())?
        .as_millis();
    Ok(Output {
        schema_version: "experimental-local-2",
        source: "local",
        observed_at_unix_ms: now,
        host,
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

#[test]
fn connect_mode_requires_absolute_config_and_rejects_removed_option() {
    assert!(parse_args(["--connect-once", "--config", "relative.json"].map(str::to_string).into_iter()).is_err());
    assert!(parse_args(["--sonarqube"].map(str::to_string).into_iter()).is_err());
    assert!(matches!(parse_args(["--connect-once", "--config", "/etc/herd/node.json"].map(str::to_string).into_iter()), Ok(Mode::Connect(_))));
    assert!(matches!(parse_args(["--connect", "--config", "/etc/herd/node.json"].map(str::to_string).into_iter()), Ok(Mode::Continuous(_))));
}

#[cfg(test)]
mod tests;
