<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Durable managed conference decisions

A managed Cricket routine SHALL preview its civil schedule without dispatching work, retain its effective source-policy decision, and persist the outcome and any queued turn with the occurrence identity.

<!-- pdac:cite id="FR-CONFIRMED-READ-ROUTINE" digest="sha256:feff81d1605b493926e10d455773a1f8d427a88b582e8bc498cfc9940c3a3cd7" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="FR-PRIVATE-TELEMETRY" digest="sha256:3f0201094c2d404e0af639180191a372fba2375b6f7795285af3f6bcee33ee51" -->

#### Scenario: An empty scheduled occurrence survives restart

- **GIVEN** an enabled managed Cricket routine with a fresh complete empty source
- **WHEN** a gateway starts for a due occurrence and the same Pack state is restarted
- **THEN** exactly one decision receipt is present with the approved schedule, policy revision and civil slot

### Requirement: Silent no-news occurrence

A verified empty or unchanged source SHALL settle as no news without requesting inference or sending a message. An unavailable source SHALL retain a separate outcome.

<!-- pdac:cite id="FR-ROUTINE-OUTCOME" digest="sha256:f29c174e1a4f07eed6ca1f9779dc0a0df12cbb802603ce4c997b0c6769d3b878" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->

#### Scenario: A deterministic preflight completes with no news

- **GIVEN** an admitted managed Cricket occurrence and a complete source with no eligible changes
- **WHEN** the scheduler evaluates the occurrence
- **THEN** the durable receipt reports no news and no delivery with zero model calls and zero Pack messages
