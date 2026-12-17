<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-CONDITIONAL-MAINTENANCE" digest="sha256:587951fe3807efcc60df557c41e1fbe95b9e321cf8c387f543a5e7bcf6f58aef" -->
<!-- pdac:cite id="UC-CONDITIONAL-MAINTENANCE" digest="sha256:b433ab3b7a0c0435abf322affa697748b4b1bfe2e388105e946d3d3a33e7d8d6" -->
<!-- pdac:cite id="BR-CONDITIONAL-CLEANUP" digest="sha256:3e95eb0ae7b5c9510df50c64c41f53e2467ae1057f0d51ee03e9c52b0949b709" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

## Context

Herd authenticates separate AgentHost containers by kernel peer credentials. Independent policy grants exact capability, node and resource tuples. Suri already has a bounded assessment API and Telegram already has a private paired-group sender. The network collector is a separate periodic workload.

## Goals / Non-Goals

Detect local pressure quickly without periodic model calls, act only within a deterministic narrow cleanup policy and retain verifiable outcomes. Keep source identity, grants, credentials and inference infrastructure independent. Broad repair, model-chosen targets and arbitrary commands are excluded.

## Decisions

Use a trusted operator-side one-shot monitor that reads local statvfs and resource counters on a one-minute timer. Persist incident state and a bounded outbox under private operator storage. New or worsening incidents can admit Suri through the existing assessment API with deduplication and cooldown; ordinary ticks do not call the model. Preserve the daily summary and configure the independent network collector for thirty minutes.

Deploy Castor as its own isolated AgentHost principal. A fixed deterministic maintenance endpoint calls only `maintenance.temp.plan` and `maintenance.temp.cleanup` for exact `bastion` / `temporary-files` scope. The gateway derives identity from kernel transport and checks independent grants. Neither the endpoint nor either tool accepts a path or command from the caller. Castor does not invoke a model for deletion decisions.

The gateway invokes a fixed Python helper with private operator-owned policy. Plans bind the authenticated bounded execution. The helper samples current pressure, bounds candidate discovery, excludes unsafe or active candidates and revalidates descriptor-anchored targets before deletion. Limits, retention, ownership, approved roots and in-use checks apply even when pressure is critical. Receipts record actual effects and remaining pressure. A failed Suri assessment cannot grant cleanup authority; policy and fresh measurements decide eligibility.

Persist stages before external effects, preserve uncertainty after interruption and avoid blind replay. Derive Telegram text from verified receipts and incident transitions; retain delivery metadata and do not claim human receipt. Repeated unchanged incidents must not become repeated inference, unbounded rescanning or duplicate success messages.

## Risks / Trade-offs

The trusted gateway and operator service retain host authority; private configuration is not available in agent containers. Generated temporary files can be reproducible while still in use, so age and ownership alone are insufficient. Finite traversal can leave candidates unexplored. Unlink races and partial failures require explicit receipts. Cleanup can relieve inode pressure without solving byte pressure, and high load may have no cleanup remedy.

## Activation and recovery

Prepare an immutable source/image identity, back up affected private state and timer configuration, and inventory initial exact roots before applying policy. Preserve all existing agent state and the inference service. Install the one-minute monitor, thirty-minute collector cadence and two exact Castor grants only during authorized supervised rollout. To stop further effects, disable the monitor and revoke the two maintenance grants. Restore previous timer configuration and release for runtime rollback; file deletions cannot be undone and must be limited to disposable generated output. Retain private receipts and do not replay uncertain work.
