---
title: Quality requirements
arc42-section: "10"
description: Quality goals and concrete scenarios for evaluating them.
---

# Quality requirements and evidence

| Scenario | Control | Evidence |
|---|---|---|
| Agent claims another name | Kernel UID mapping; manifest name must match | Real MAF process cannot initialize as Spider under Suricata UID |
| Model asks for unauthorized action | Independent gateway grant and fixed adapter | Unit/adversarial tests reject mutation, scope and malicious arguments |
| Two processes compete for inference | One central bounded admission broker | Concurrent independent Python clients observe peak one, excess same-agent request denied |
| Unbounded tool loop/model outage | Ledger limits, retries, deadlines, circuit | Fake model loop and 503 retry integration tests |
| Lost VPN/control-plane connection | Edge local authorization and bounded spool | Offline→authenticated reconnect integration test |
| Compromised agent touches secrets/network | Dedicated UID plus tested Landlock/seccomp | Real Linux peer read, policy write, Docker and socket denial test; isolated MAF flow |
| Restart/replay | Durable run IDs and reserved operation receipts | Duplicate events, conflicting keys and restart-ledger tests |
| Cancelled inference may continue upstream | Persistent fail-closed quarantine | Active-request cancellation integration test; liveness remains available |

`./run/check.sh` is the reproducible local qualification command. Real inference
smoke and real cached source reads are separately recorded in status. Simultaneous
container UIDs/cgroup limits are locally verified; distributed mTLS remains unqualified.
