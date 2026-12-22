<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-CONFIRMED-READ-ROUTINE" digest="sha256:feff81d1605b493926e10d455773a1f8d427a88b582e8bc498cfc9940c3a3cd7" -->
<!-- pdac:cite id="FR-ROUTINE-OUTCOME" digest="sha256:f29c174e1a4f07eed6ca1f9779dc0a0df12cbb802603ce4c997b0c6769d3b878" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="FR-PRIVATE-TELEMETRY" digest="sha256:3f0201094c2d404e0af639180191a372fba2375b6f7795285af3f6bcee33ee51" -->

## Why

Herd #67 needs a bounded trigger that can visibly complete without model work when a verified source has no new evidence.

## What Changes

Add a local candidate for a managed Cricket snapshot check to Pack. Preview a schedule, save it paused, and retain an auditable decision before dispatch. Reuse the existing read-only worker and Pack slot recovery. Keep collector and publication ownership separate.

## Capabilities

- `managed-cricket-trigger`: a fixed snapshot preflight and durable trigger receipt.

## Product scope

The implementation qualifies the existing read-only routine boundaries locally. `CHG-MANAGED-TRIGGERS` remains proposed for the managed scheduling product surface. Production activation and timer ownership transfer are outside this delivery.
