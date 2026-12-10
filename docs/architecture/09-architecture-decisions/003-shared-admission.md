# ADR 003 — Shared admission and bounded execution

Status: accepted.
Date: 2026-12-10.

The existing NInfer server has concurrency 3/pending 3 for all clients; that does
not implement Herd's authenticated concurrency-one contract. Use a single UDS
broker with one locked state directory, bounded queue, per-principal occupancy,
priority plus aging, persistent event/run counters, deadlines and token limits.
This is shared across AgentHost processes and requires no changes to serving.

Per-process semaphores alone would permit aggregate saturation. Redis/RabbitMQ
would add infrastructure without solving an observed requirement. The broker is
a single local availability boundary; deterministic reads remain usable during
model outage. Ambiguous active cancellation quarantines inference persistently
until an operator verifies upstream quiescence, favoring safety over availability.
