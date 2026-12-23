---
title: Architecture decisions
arc42-section: "09"
description: Important architecture decisions and links to their records.
---

# Architecture decisions

Each record states whether it describes an accepted local mechanism or a proposed change. The local container deployment is qualified; future edge transports remain pending.

- [ADR 008: Operator agent definitions](008-operator-agent-definitions.md) — accepted, 2026-12-10.
- [ADR 007: Aspire container deployment](007-aspire-containers.md) — accepted and deployed locally, 2026-12-10.
- [ADR 006: Evidence and controlled autonomy](006-controlled-autonomy.md) — accepted, 2026-12-10.
- [ADR 005: Deterministic edge runtime and local policy](005-edge-runtime.md) — accepted, 2026-12-10.
- [ADR 001: Independent repository and verified migration](001-independent-product.md) — accepted, 2026-12-10.
- [ADR 002: MAF, generic host and configured inference](002-agent-runtime.md) — accepted, 2026-12-10.
- [ADR 004: Process identities and capability boundary](004-security-boundary.md) — accepted; container qualification in ADR 007, 2026-12-10.
- [ADR 003: Shared admission and bounded execution](003-shared-admission.md) — accepted, 2026-12-10.

This directory is the sole ADR home, as defined by the installed ArcShape package.
There is no competing `docs/adr` tree.

- [ADR 009: Living product foundation](009-living-product-foundation.md) — local engineering adoption; product approval and integration pending.
- [ADR 010: Durable trusted-LAN investigation](010-trusted-lan-investigation.md) — proposed; narrow product approval/apply and implementation qualification pending.

- [ADR 011: Named animal individuals and SQLite catalog](011-agent-individual-catalog.md)

- [ADR 012: Conditional host maintenance](012-conditional-maintenance.md) — owner-approved narrow temporary-cleanup exception, 2026-12-17; runtime qualification is separate.

- [ADR 013: Isolated read-only node gateway](013-readonly-node-gateway.md) — accepted for a source experiment, 2026-12-17; operational enrollment and deployment deferred.

- [ADR 015: DomusMind calls Shepherd for scoped evidence selection](015-family-specialist-evidence.md) — proposed.
- [ADR 016: Answer from admitted household document evidence](016-document-evidence-answers.md) — proposed, 2026-12-22.
- [ADR 017: Coordinate typed family chat intents](017-family-intent-coordination.md) — proposed.
- [ADR 019: Gate one managed routine on source changes](019-managed-cricket-trigger.md) — proposed.

## Proposed Telegram entry

[ADR 014](./014-telegram-entry.md) compares a Herd entry point with the existing DomusMind receiver. Review through [#83](https://github.com/juangcarmona/herd/issues/83) before any handover.
