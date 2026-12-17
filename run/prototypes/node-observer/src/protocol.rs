use serde::{Deserialize, Serialize};
use serde_json::value::RawValue;
use sha2::{Digest, Sha256};

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
pub struct PollResponse {
    pub request: Option<Box<RawValue>>,
    #[serde(rename = "requestDigest")]
    pub request_digest: Option<String>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
pub struct Request {
    pub protocol: String,
    pub request_id: String,
    pub node: String,
    pub origin_agent: String,
    pub capability: String,
    pub resource: String,
    pub runtime_instances: Vec<String>,
    pub issued_at_ms: i64,
    pub deadline_ms: i64,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Reply {
    pub protocol: &'static str,
    pub request_id: String,
    pub node: String,
    pub request_digest: String,
    pub status: &'static str,
    pub sample: Option<super::runtime::Sample>,
}

pub fn parse_poll(bytes: &[u8]) -> Result<(Option<Request>, Option<String>), String> {
    if bytes.len() > 8192 { return Err("poll response exceeds limit".into()); }
    let response: PollResponse = serde_json::from_slice(bytes).map_err(|_| "invalid poll response".to_owned())?;
    match (response.request, response.request_digest) {
        (None, None) => Ok((None, None)),
        (Some(raw), Some(digest)) => {
            if !valid_digest(&digest) || digest_for(raw.get().as_bytes()) != digest {
                return Err("poll request digest mismatch".into());
            }
            let request: Request = serde_json::from_str(raw.get()).map_err(|_| "invalid node request".to_owned())?;
            Ok((Some(request), Some(digest)))
        }
        _ => Err("incomplete poll response".into()),
    }
}

pub fn validate_request(request: &Request, node: &str, allowed: &[String], now: i64) -> Result<(), String> {
    if request.protocol != "herd-node-read/1" { return Err("unsupported protocol".into()); }
    super::config::validate_guid_n(&request.request_id)?;
    super::config::validate_agent_id(&request.origin_agent)?;
    if request.node != node || request.capability != "node.inventory.read" || request.resource != "inventory" {
        return Err("request scope rejected".into());
    }
    if request.issued_at_ms > now + 1000 || request.issued_at_ms < now - 3000
        || request.deadline_ms <= now || request.deadline_ms > now + 2000 || request.deadline_ms <= request.issued_at_ms
        || request.deadline_ms - request.issued_at_ms > 2000 {
        return Err("request time window rejected".into());
    }
    if !super::config::unique_safe_ids(&request.runtime_instances)
        || request.runtime_instances.iter().any(|id| !allowed.contains(id)) {
        return Err("runtime selection rejected".into());
    }
    Ok(())
}

pub fn digest_for(bytes: &[u8]) -> String {
    Sha256::digest(bytes).iter().map(|byte| format!("{byte:02x}")).collect()
}

pub fn valid_digest(value: &str) -> bool {
    value.len() == 64 && value.bytes().all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_exact_node_grant_time_and_selection() {
        let now = 100_000;
        let request = Request { protocol: "herd-node-read/1".into(), request_id: "a".repeat(32), node: "node-home".into(),
            origin_agent: "b".repeat(32), capability: "node.inventory.read".into(), resource: "inventory".into(),
            runtime_instances: vec!["api-1".into()], issued_at_ms: now - 500, deadline_ms: now + 1000 };
        assert!(validate_request(&request, "node-home", &["api-1".into()], now).is_ok());
        assert!(validate_request(&request, "node-almorox", &["api-1".into()], now).is_err());
        assert!(validate_request(&request, "node-home", &[], now).is_err());
        let mut expired = request;
        expired.deadline_ms = now - 1;
        assert!(validate_request(&expired, "node-home", &["api-1".into()], now).is_err());
    }

    #[test]
    fn rejects_digest_mismatch_unknown_duplicate_fields_and_oversize() {
        let request = r#"{"protocol":"herd-node-read/1","requestId":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","node":"node-home","originAgent":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","capability":"node.inventory.read","resource":"inventory","runtimeInstances":[],"issuedAtMs":1,"deadlineMs":2}"#;
        let digest = digest_for(request.as_bytes());
        assert!(parse_poll(format!(r#"{{"request":{request},"requestDigest":"{digest}"}}"#).as_bytes()).is_ok());
        assert!(parse_poll(format!(r#"{{"request":{request},"requestDigest":"{}"}}"#, "0".repeat(64)).as_bytes()).is_err());
        assert!(parse_poll(format!(r#"{{"request":{request},"request":{request},"requestDigest":"{digest}"}}"#).as_bytes()).is_err());
        assert!(parse_poll(&vec![b' '; 8193]).is_err());
    }
}
