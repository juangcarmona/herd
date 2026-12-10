# ADR 005 — Deterministic edge runtime and local authorization

Status: accepted for local contracts; distributed transport/deployment deferred.
Date: 2026-12-10.

Edges run deterministic observations without LLMs. Register an authenticated node,
advertise only independently granted capabilities, heartbeat, deliver provenance-
bound observations and retain one bounded offline health batch. Local typed command
execution permits only an exact own-node host-health read; mutations are denied.
The central registry rejects impersonation, inferred facts and conflicting replay.

Local UDS tests demonstrate registration, data delivery and reconnect. Distributed
HTTPS/mTLS requires explicit certificate-to-node mapping and enrollment review;
WireGuard connectivity does not supply agent identity. Do not install new remote
runtimes without authorization. RabbitMQ has no demonstrated advantage for this
small verified flow and is not introduced. Essential home automation remains local.
