# ADR 019 — Gate one managed routine on source changes

Status: proposed.

[Herd #67](https://github.com/juangcarmona/herd/issues/67) needs a first managed routine with a visible outcome even when it performs no model work. Use the existing operator Pack, its owned state file and its civil-time scheduler. The candidate adds a fixed Cricket mode to read a trusted conference snapshot before dispatching a turn. Creating it leaves the schedule paused. A side-effect-free preview shows the next prospective local slot. Resuming requires an explicit operator action.

The gateway's preflight checks Cricket's exact conference read grant and manifest before it opens the snapshot. Fresh, complete and empty evidence or an unchanged verified revision yields an audit receipt and no Pack turn. Incomplete evidence yields an unavailable result. A new revision queues at most one read-only Cricket turn under existing gateway admission. The worker's actual read must match the admitted revision to settle it as verified. Retain the occurrence decision and state transition atomically in the existing Pack store.

The operator workspace represents one trusted control surface. Its receipts identify that surface and the exact schedule approval rather than inventing individual identities. The audit carries an effective policy digest and a link to the worker execution, with no source body or prompt.

A separate scheduler or generic execution endpoint would duplicate existing ownership and replay controls. The existing per-job timers keep their ownership. The [runtime view](../06-runtime-view/managed-cricket-trigger.md) describes the exact isolation and recovery tested locally. The [Product Change](../../product/changes/active/chg-managed-triggers/change.md) remains proposed.
