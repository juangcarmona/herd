use serde::{Deserialize, Serialize};
use std::{
    fs,
    io::Read,
    os::{fd::AsRawFd, unix::fs::{MetadataExt, OpenOptionsExt}},
    path::{Path, PathBuf},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
use ureq::tls::{parse_pem, Certificate, ClientCert, PemItem, PrivateKey, RootCerts, TlsConfig};

const BUDGET: Duration = Duration::from_millis(2000);
const MAX_REPLAY_IDS: usize = 1024;

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
struct ReplayState {
    entries: Vec<ReplayEntry>,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
struct ReplayEntry {
    request_id: String,
    digest: String,
    deadline_ms: i64,
}

pub fn run(config_path: &Path) -> Result<(), String> {
    let started = Instant::now();
    let config = super::config::Config::load(config_path)?;
    let poll_policy = config.policy()?;
    let agent = tls_agent(&config, remaining(started)?)?;
    let poll_url = format!("{}/node/v1/poll", config.endpoint);
    let response = agent.get(&poll_url).call().map_err(|_| "gateway poll failed".to_owned())?;
    if response.status() != 200 { return Err("gateway poll rejected".into()); }
    let poll_bytes = read_response(response, 8192)?;
    let (request, digest) = super::protocol::parse_poll(&poll_bytes)?;
    let Some(request) = request else {
        println!("{{\"status\":\"idle\"}}");
        return Ok(());
    };
    let digest = digest.expect("digest accompanies a request");
    let now = now_ms()?;
    let valid = super::protocol::validate_request(&request, &config.node, &poll_policy.runtime_instances, now).is_ok();
    let granted = exact_grant(&poll_policy, &request);
    let mut status = if valid && granted { "unavailable" } else { "denied" };
    let mut sample = None;

    if valid && granted {
        let current = config.policy()?;
        let current_valid = exact_grant(&current, &request)
            && super::protocol::validate_request(&request, &config.node, &current.runtime_instances, now_ms()?).is_ok();
        if current_valid && claim_replay(&config.replay_file, &request.request_id, &digest, request.deadline_ms, now_ms()?)? {
            match super::runtime::sample(&config.node, &request.runtime_instances, &config.projection_file) {
                Ok(observed) => {
                    let current = config.policy()?;
                    if exact_grant(&current, &request)
                        && super::protocol::validate_request(&request, &config.node, &current.runtime_instances, now_ms()?).is_ok() {
                        sample = Some(observed);
                        status = "observed";
                    } else { status = "denied"; }
                }
                Err(_) => status = "unavailable",
            }
        } else if current_valid { status = "denied"; }
    }

    let result_policy = config.policy()?;
    if !exact_grant(&result_policy, &request)
        || super::protocol::validate_request(&request, &config.node, &result_policy.runtime_instances, now_ms()?).is_err() {
        status = "denied";
        sample = None;
    }
    let reply = super::protocol::Reply { protocol: "herd-node-read/1", request_id: request.request_id.clone(),
        node: config.node.clone(), request_digest: digest, status, sample };
    let bytes = serde_json::to_vec(&reply).map_err(|_| "result serialization failed".to_owned())?;
    if bytes.len() > 32768 { return Err("result exceeds limit".into()); }
    if started.elapsed() >= BUDGET { return Err("request budget expired".into()); }
    let response_budget = remaining_until(started, request.deadline_ms)?;
    let result_agent = tls_agent(&config, response_budget)?;
    let result_url = format!("{}/node/v1/result", config.endpoint);
    let response = result_agent.post(&result_url).header("content-type", "application/json")
        .send(bytes).map_err(|_| "gateway result failed".to_owned())?;
    if response.status() != 200 { return Err("gateway result rejected".into()); }
    println!("{}", serde_json::to_string(&serde_json::json!({"status": status}))
        .map_err(|_| "result summary serialization failed".to_owned())?);
    Ok(())
}

fn exact_grant(policy: &super::config::Policy, request: &super::protocol::Request) -> bool {
    policy.grants.iter().any(|grant| grant.origin_agent == request.origin_agent
        && grant.capability == "node.inventory.read" && grant.node == request.node
        && grant.resource == "inventory")
}

fn claim_replay(path: &Path, request_id: &str, digest: &str, deadline: i64, now: i64) -> Result<bool, String> {
    let parent = path.parent().ok_or_else(|| "replay directory missing".to_owned())?;
    super::config::validate_path_components(parent)?;
    let lock_path = PathBuf::from(format!("{}.lock", path.display()));
    let mut lock_options = fs::OpenOptions::new();
    lock_options.read(true).write(true).create(true).mode(0o600).custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC);
    let lock_file = lock_options.open(&lock_path).map_err(|_| "replay lock unavailable".to_owned())?;
    let lock_meta = lock_file.metadata().map_err(|_| "replay lock unavailable".to_owned())?;
    if !lock_meta.is_file() || lock_meta.uid() != unsafe { libc::geteuid() } || lock_meta.mode() & 0o077 != 0
        || unsafe { libc::flock(lock_file.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } != 0 {
        return Err("replay lock rejected".into());
    }
    let mut state = match fs::symlink_metadata(path) {
        Ok(_) => serde_json::from_slice::<ReplayState>(&super::config::read_protected(path, 65536, true)?)
            .map_err(|_| "invalid replay state".to_owned())?,
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => ReplayState { entries: Vec::new() },
        Err(_) => return Err("replay state unavailable".into()),
    };
    if state.entries.len() > MAX_REPLAY_IDS { return Err("replay state exceeds capacity".into()); }
    state.entries.retain(|entry| entry.deadline_ms >= now);
    if state.entries.iter().any(|entry| entry.request_id == request_id) { return Ok(false); }
    if state.entries.len() >= MAX_REPLAY_IDS { return Err("replay state full".into()); }
    state.entries.push(ReplayEntry { request_id: request_id.into(), digest: digest.into(), deadline_ms: deadline });
    let bytes = serde_json::to_vec(&state).map_err(|_| "replay serialization failed".to_owned())?;
    super::config::write_protected_atomic(path, &bytes)?;
    Ok(true)
}

fn tls_agent(config: &super::config::Config, timeout: Duration) -> Result<ureq::Agent, String> {
    let cert_bytes = super::config::read_protected(&config.certificate_file, 32768, false)?;
    let key_bytes = super::config::read_protected(&config.private_key_file, 16384, true)?;
    let root_bytes = super::config::read_protected(&config.trust_certificate_file, 32768, false)?;
    let certs = parse_certificates(&cert_bytes)?;
    let key = PrivateKey::from_pem(&key_bytes).map_err(|_| "client private key invalid".to_owned())?;
    let roots = parse_certificates(&root_bytes)?;
    let client = ClientCert::new_with_certs(&certs, key);
    let tls = TlsConfig::builder().client_cert(Some(client)).root_certs(RootCerts::Specific(std::sync::Arc::new(roots))).build();
    Ok(ureq::Agent::config_builder().tls_config(tls).timeout_global(Some(timeout))
        .max_response_header_size(8192).max_redirects(0).http_status_as_error(false).proxy(None).build().into())
}

fn parse_certificates(bytes: &[u8]) -> Result<Vec<Certificate<'static>>, String> {
    let mut certificates = Vec::new();
    for item in parse_pem(bytes) {
        match item.map_err(|_| "certificate file invalid".to_owned())? {
            PemItem::Certificate(cert) => certificates.push(cert),
            PemItem::PrivateKey(_) => return Err("unexpected private key in certificate file".into()),
            _ => return Err("unexpected PEM item".into()),
        }
    }
    if certificates.is_empty() { return Err("certificate file contains no certificates".into()); }
    Ok(certificates)
}

fn read_response(mut response: ureq::http::Response<ureq::Body>, limit: u64) -> Result<Vec<u8>, String> {
    let mut bytes = Vec::new();
    response.body_mut().with_config().limit(limit + 1).reader().take(limit + 1)
        .read_to_end(&mut bytes).map_err(|_| "gateway response invalid".to_owned())?;
    if bytes.len() as u64 > limit { return Err("gateway response exceeds limit".into()); }
    Ok(bytes)
}

fn remaining(started: Instant) -> Result<Duration, String> {
    BUDGET.checked_sub(started.elapsed()).filter(|duration| !duration.is_zero())
        .ok_or_else(|| "request budget expired".into())
}

fn remaining_until(started: Instant, deadline_ms: i64) -> Result<Duration, String> {
    let deadline = deadline_ms.checked_sub(now_ms()?).filter(|ms| *ms > 0)
        .map(|ms| Duration::from_millis(ms as u64)).ok_or_else(|| "request deadline expired".to_owned())?;
    Ok(remaining(started)?.min(deadline))
}

fn now_ms() -> Result<i64, String> {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis() as i64)
        .map_err(|_| "clock unavailable".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir() -> PathBuf {
        static NEXT: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        let sequence = NEXT.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let path = PathBuf::from("/tmp").join(format!("herd-replay-{}-{}-{sequence}", std::process::id(), now_ms().unwrap()));
        fs::create_dir(&path).unwrap();
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o700)).unwrap();
        path
    }

    #[test]
    fn replay_is_persisted_rejected_after_reload_and_expires() {
        let dir = temp_dir();
        let path = dir.join("replay.json");
        assert!(claim_replay(&path, &"a".repeat(32), &"b".repeat(64), 1000, 100).unwrap());
        assert!(!claim_replay(&path, &"a".repeat(32), &"b".repeat(64), 1000, 200).unwrap());
        assert!(claim_replay(&path, &"a".repeat(32), &"c".repeat(64), 2000, 1001).unwrap());
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn replay_fails_closed_for_duplicate_keys_and_oversize_state() {
        let dir = temp_dir();
        let path = dir.join("replay.json");
        fs::write(&path, r#"{"entries":[],"entries":[]}"#).unwrap();
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600)).unwrap();
        assert!(claim_replay(&path, &"a".repeat(32), &"b".repeat(64), 1000, 100).is_err());
        fs::write(&path, vec![b' '; 65537]).unwrap();
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600)).unwrap();
        assert!(claim_replay(&path, &"a".repeat(32), &"b".repeat(64), 1000, 100).is_err());
        fs::remove_dir_all(dir).unwrap();
    }
}
