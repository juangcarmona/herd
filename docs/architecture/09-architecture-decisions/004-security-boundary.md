# ADR 004 — Process identities and typed capability gateway

Status: accepted; dedicated production account deployment pending.
Date: 2026-12-10.

Authenticate local peers with Linux SO_PEERCRED and map each unique UID to one
operator-owned principal. Do not trust caller agent IDs, model output or MAF
middleware as the authorization boundary. Exact independent capability/node/resource
grants intersect requested manifest authority; adapters take validated typed input.
No general shell or administrative keys/socket are exposed to agents.

Use systemd dedicated users plus read-only configuration, own state and cgroups.
The tested launcher adds Landlock/seccomp, preconnecting one gateway FD before
blocking new connections. Kernel ABI 8 alone cannot mediate pathname Unix connects;
therefore socket-family restrictions alone are insufficient. The gateway and
adapters initially share a trusted process; split privileged adapters only when
real capabilities justify another boundary. An identity platform or microVM is
not required for this bounded first step.
