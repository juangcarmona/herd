use serde::Deserialize;
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Component, Path, PathBuf},
};

#[derive(Debug, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
pub struct Config {
    pub node: String,
    pub endpoint: String,
    pub certificate_file: PathBuf,
    pub private_key_file: PathBuf,
    pub trust_certificate_file: PathBuf,
    pub policy_file: PathBuf,
    pub projection_file: PathBuf,
    pub replay_file: PathBuf,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
pub struct Policy {
    pub grants: Vec<Grant>,
    pub runtime_instances: Vec<String>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
pub struct Grant {
    pub origin_agent: String,
    pub capability: String,
    pub node: String,
    pub resource: String,
}

impl Config {
    pub fn load(path: &Path) -> Result<Self, String> {
        ensure_not_root()?;
        let bytes = read_protected(path, 8192, false)?;
        let config: Self = serde_json::from_slice(&bytes).map_err(|_| "invalid config".to_owned())?;
        validate_node(&config.node)?;
        validate_endpoint(&config.endpoint)?;
        for path in [&config.certificate_file, &config.private_key_file, &config.trust_certificate_file,
            &config.policy_file, &config.projection_file, &config.replay_file] {
            if !path.is_absolute() || path.components().any(|c| matches!(c, Component::ParentDir)) {
                return Err("config paths must be absolute normalized paths".into());
            }
        }
        Ok(config)
    }

    pub fn policy(&self) -> Result<Policy, String> {
        let bytes = read_protected(&self.policy_file, 32768, false)?;
        let policy: Policy = serde_json::from_slice(&bytes).map_err(|_| "invalid local policy".to_owned())?;
        if policy.runtime_instances.len() > 32 || !unique_safe_ids(&policy.runtime_instances) {
            return Err("invalid local runtime allowlist".into());
        }
        for grant in &policy.grants {
            validate_agent_id(&grant.origin_agent)?;
            if grant.capability != "node.inventory.read" || grant.resource != "inventory" || grant.node != self.node {
                continue;
            }
        }
        Ok(policy)
    }
}

pub fn read_protected(path: &Path, limit: usize, private: bool) -> Result<Vec<u8>, String> {
    validate_path_components(path)?;
    let before = fs::symlink_metadata(path).map_err(|_| "protected file unavailable".to_owned())?;
    validate_file_metadata(&before, private)?;
    let mut options = OpenOptions::new();
    options.read(true).custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC);
    let file = options.open(path).map_err(|_| "protected file unavailable".to_owned())?;
    let after = file.metadata().map_err(|_| "protected file unavailable".to_owned())?;
    validate_file_metadata(&after, private)?;
    if before.ino() != after.ino() || before.dev() != after.dev() {
        return Err("protected file changed during open".into());
    }
    let mut bytes = Vec::new();
    file.take((limit + 1) as u64).read_to_end(&mut bytes).map_err(|_| "protected file read failed".to_owned())?;
    if bytes.len() > limit { return Err("protected file exceeds size limit".into()); }
    Ok(bytes)
}

pub fn write_protected_atomic(path: &Path, bytes: &[u8]) -> Result<(), String> {
    let parent = path.parent().ok_or_else(|| "replay directory missing".to_owned())?;
    validate_path_components(parent)?;
    let parent_meta = fs::symlink_metadata(parent).map_err(|_| "replay directory unavailable".to_owned())?;
    validate_directory_metadata(&parent_meta)?;
    if fs::symlink_metadata(path).is_ok() { validate_path_components(path)?; }
    let temp = parent.join(format!(".node-observer-{}.tmp", std::process::id()));
    let mut file = OpenOptions::new().write(true).create_new(true).mode(0o600)
        .custom_flags(libc::O_NOFOLLOW | libc::O_CLOEXEC).open(&temp)
        .map_err(|_| "replay temporary file unavailable".to_owned())?;
    let result = (|| {
        file.write_all(bytes).map_err(|_| "replay write failed".to_owned())?;
        file.sync_all().map_err(|_| "replay sync failed".to_owned())?;
        fs::rename(&temp, path).map_err(|_| "replay replace failed".to_owned())?;
        File::open(parent).and_then(|directory| directory.sync_all()).map_err(|_| "replay directory sync failed".to_owned())
    })();
    if result.is_err() { let _ = fs::remove_file(&temp); }
    result
}

fn validate_file_metadata(meta: &fs::Metadata, private: bool) -> Result<(), String> {
    if !meta.is_file() || meta.uid() != unsafe { libc::geteuid() } || meta.mode() & 0o022 != 0
        || (private && meta.mode() & 0o077 != 0) {
        return Err("protected file ownership or permissions rejected".into());
    }
    Ok(())
}

fn validate_directory_metadata(meta: &fs::Metadata) -> Result<(), String> {
    if !meta.is_dir() || meta.uid() != unsafe { libc::geteuid() } || meta.mode() & 0o022 != 0 {
        return Err("protected directory ownership or permissions rejected".into());
    }
    Ok(())
}

pub fn validate_path_components(path: &Path) -> Result<(), String> {
    if !path.is_absolute() { return Err("protected path must be absolute".into()); }
    let mut current = PathBuf::from("/");
    for component in path.components() {
        match component {
            Component::RootDir => continue,
            Component::Normal(part) => current.push(part),
            _ => return Err("protected path is not normalized".into()),
        }
        let metadata = fs::symlink_metadata(&current).map_err(|_| "protected path unavailable".to_owned())?;
        if metadata.file_type().is_symlink() { return Err("symbolic links are not allowed".into()); }
        if metadata.is_dir() {
            let trusted_tmp = current == Path::new("/tmp") && metadata.uid() == 0 && metadata.mode() & 0o1000 != 0;
            if (!trusted_tmp && metadata.mode() & 0o022 != 0) || (metadata.uid() != 0 && metadata.uid() != unsafe { libc::geteuid() }) {
                return Err("protected path ancestor is writable by another owner".into());
            }
        }
    }
    Ok(())
}

pub fn ensure_not_root() -> Result<(), String> {
    if unsafe { libc::geteuid() } == 0 { Err("observer must not run as root".into()) } else { Ok(()) }
}

pub fn validate_node(value: &str) -> Result<(), String> {
    validate_agent_id(value)
}

pub fn validate_agent_id(value: &str) -> Result<(), String> {
    if value.is_empty() || value.len() > 64 || !value.as_bytes()[0].is_ascii_lowercase()
        || !value.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'.' || b == b'-') {
        return Err("invalid node identifier".into());
    }
    Ok(())
}

pub fn validate_guid_n(value: &str) -> Result<(), String> {
    if value.len() != 32 || !value.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err("invalid GUID N identifier".into());
    }
    Ok(())
}

pub fn unique_safe_ids(values: &[String]) -> bool {
    use std::collections::HashSet;
    values.len() <= 32 && values.iter().all(|id| validate_agent_id(id).is_ok()) && values.iter().collect::<HashSet<_>>().len() == values.len()
}

pub fn safe_id(value: &str) -> bool {
    !value.is_empty() && value.len() <= 128 && value.bytes().all(|b| b.is_ascii_alphanumeric() || b"._:-".contains(&b))
}

pub fn validate_endpoint(value: &str) -> Result<(), String> {
    let authority = value.strip_prefix("https://").ok_or_else(|| "endpoint must use HTTPS".to_owned())?;
    if authority.is_empty() || authority.bytes().any(|b| b"/?#@".contains(&b)) || authority.chars().any(char::is_control) {
        return Err("endpoint must contain only an HTTPS host and port".into());
    }
    let port = authority.rsplit_once(':').and_then(|(_, port)| port.parse::<u16>().ok())
        .filter(|port| *port > 0).ok_or_else(|| "endpoint port is invalid".to_owned())?;
    let host = authority.rsplit_once(':').unwrap().0;
    let valid_host = if host.starts_with('[') && host.ends_with(']') {
        host[1..host.len()-1].parse::<std::net::Ipv6Addr>().is_ok()
    } else {
        !host.is_empty() && host.len() <= 253 && host.split('.').all(|label| !label.is_empty() && label.len() <= 63
            && label.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-') && !label.starts_with('-') && !label.ends_with('-'))
    };
    if !valid_host || port == 0 { return Err("endpoint host or port is invalid".into()); }
    Ok(())
}
