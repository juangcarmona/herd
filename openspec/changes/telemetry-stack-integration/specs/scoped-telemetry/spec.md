<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Read independently authorized telemetry evidence
The gateway SHALL authenticate the caller, require the exact declared capability/node/resource grant and return only the permitted telemetry observation with source and freshness distinctions.

<!-- pdac:cite id="UC-READ-OBSERVATIONS" digest="sha256:6c33016475febf1180da49d34febd4b7efae9ceaa7e949ec71ecd9687b7f1ea6" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

#### Scenario: Four node resource reads
- **GIVEN** independently configured exact metrics grants and a private read-only source credential
- **WHEN** the caller requests each of the four logical nodes
- **THEN** fixed queries return only that node's allowed measurements and original sample times
- **AND** the backend's `node-almo` alias does not change Herd's `node-almorox` identifier

#### Scenario: Missing, stale or inaccessible evidence
- **WHEN** samples are absent, stale, malformed, oversized or unavailable
- **THEN** the result preserves those limitations without substituting a healthy or zero-valued observation

#### Scenario: Scope and request bounds
- **WHEN** a caller supplies another node, an ungranted service, arbitrary query text, unknown fields or an unsupported time window
- **THEN** validation or policy denies the request before backend access
- **AND** response bytes, event counts, timeouts and the existing run budgets bound source work

### Requirement: Preserve principal-owned execution inspection
The product SHALL return only the authenticated agent's run metadata and preserve unavailable evidence as unknown.

<!-- pdac:cite id="FR-PRIVATE-TELEMETRY" digest="sha256:3f0201094c2d404e0af639180191a372fba2375b6f7795285af3f6bcee33ee51" -->
<!-- pdac:cite id="UC-INSPECT-EXECUTION" digest="sha256:d26a361755fb4e972ec3ec6be01c57b3a6930c7b774fdd56524f1a2a7a4c1f77" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

#### Scenario: Another agent appears in a trace or shared service log
- **WHEN** source results include another principal's execution metadata
- **THEN** foreign log records are rejected and foreign spans are excluded
- **AND** lookup of a foreign execution is denied before source access

#### Scenario: Completed own execution
- **WHEN** an agent requests a retained execution that it owns
- **THEN** closure does not erase ownership and a bounded authorized trace summary can be returned
- **AND** same-key replay never re-queries the backend or returns a persisted evidence payload
