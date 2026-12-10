# ADR 007: Deploy four isolated containers through Aspire

- Status: accepted and qualified locally
- Date: 2026-12-10

## Context

The owner explicitly requires the new Herd application and four containers in
Aspire. Running the old MAF DevUI with four logical roles does not satisfy this.
Unprivileged host user namespace mapping is unavailable on Bastion; Docker is
already installed and accessible to the trusted operator.

## Decision

Aspire owns a host gateway executable and four generic AgentHost containers with
separate numeric UIDs and named state volumes. Agents retain MAF and use the
kernel-authenticated UDS API. The gateway retains exact policy and one shared
inference admission owner. No container receives Docker, SSH, HA credentials or
direct inference access. Fixed read adapters stay in the trusted host gateway.

Container resource limits, read-only roots, capability dropping and namespace
separation combine with fail-closed Landlock filesystem/TCP restrictions and
seccomp socket-family restrictions. TCP listeners serve private-LAN agent pages;
all outbound TCP and IP datagrams are denied. Dedicated group 1003 permits UDS
access while gateway SO_PEERCRED chooses the principal. No userns-remap is used.

Disable Aspire 17 automatic client/server certificate injection for these HTTP/
UDS-only containers; copying files into their read-only root otherwise fails.
The server-certificate opt-out requires a narrowly scoped experimental diagnostic
suppression against the pinned Aspire 17.0.0 API. TLS remains enabled for Aspire.

## Consequences and qualification

Four real temporary containers complete MAF/tool round trips with fake inference;
peak model concurrency is one. Tests prove distinct authenticated roles, unknown
UID denial, identity-header forgery rejection, direct TCP/UDP/Docker denial,
protected writes, capability dropping, resource configuration and state retention
across restart. Four real-model assessments separately exercised the actual host,
map, remote cached routes and HA projections. Aspire reports all resources healthy.

The gateway remains trusted and runs as the operator; it is not an isolated
privileged adapter service. LAN clients are trusted; user authentication and
Internet publication are outside this deployment. New edge runtimes, authoritative
VPN handshake diagnostics, live HA API readings and real repairs remain deferred.
