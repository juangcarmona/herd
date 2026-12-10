---
title: Cross-cutting concepts
arc42-section: "08"
description: Concepts and rules that affect multiple building blocks.
---

# Crosscutting concepts

Strict JSON contracts reject duplicate/unknown fields. Agent requests and
operator grants remain independent; there are no self-granted permissions.
Kernel UID authenticates the local principal; execution IDs bind budgets and
scope. Dedicated account and protected policy ownership are deployment invariants.

Evidence records source, node, resource, observation type, timestamp, freshness
interval, provenance and configured/observed/inferred/unknown classification.
Edge ingestion accepts observed data only from the registered node's identity.
It preserves newer samples over delayed delivery and rejects conflicting replay.
A compromised node can lie about its own measurements: attribution proves the
sender, not physical truth. No inference is promoted into authoritative facts.

Existing household inventory remains the concrete site/device/network map.
Contracts enumerate sites, networks, nodes, devices, services, containers,
interfaces, routes, peers, sensors, capabilities, identities, dependencies,
incidents and desired/observed state. Full CRUD for all these kinds is deferred;
this release persists bounded observations and reuses the working map.

Agent execution memory is currently bounded operational run metadata in each
agent's private state directory, not an unrestricted semantic memory or a global
cross-agent transcript. Long-term evidence-aware agent memory is deferred.

OpenTelemetry exports capability/model traces, ASP.NET request traces, model
latency, usage counters and queue depth. Run ledgers retain actual/reserved tokens
and tool/iteration counts. Audit contains decisions and IDs, not payloads, prompts
or credentials. Set standard OTEL exporter variables and trust roots externally.
No telemetry collector is required for application liveness.

[Security model and adversarial review](security.md).
