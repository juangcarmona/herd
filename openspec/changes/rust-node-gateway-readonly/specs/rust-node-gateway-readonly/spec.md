<!-- pdac-scope: cited -->

## ADDED Requirements

### Requirement: Read selected inventory from one enrolled node

The candidate SHALL allow an agent request authenticated by Herd’s real gateway to obtain a bounded, read-only inventory observation from the selected node, when the request is valid and both Herd policy and node-local policy authorize the exact node, resource and capability. An operator may initiate that agent request through existing interaction surfaces; this candidate adds no operator identity or direct operator adapter route. The node identity SHALL come from authenticated transport and SHALL NOT stand in for or supply the originating agent identity.

<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->

<!-- pdac:cite id="FR-NODE-RUNTIME-OBSERVATIONS" digest="sha256:a25a30d09b35fdce7e1f4ae5d135ee8dd246721333aa7c3caf1e677c770f772c" -->

#### Scenario: Operator initiates an authorized agent read
- **GIVEN** one enrolled node, an exact central grant and an independent matching node-local grant for a selected inventory resource
- **WHEN** an operator asks an authorized agent for that resource through existing Herd interaction surfaces
- **THEN** the node returns only the bounded typed projection for its own identity
- **AND** Herd records the authenticated node, gateway principal, resource, decision and source timestamp in the result provenance

#### Scenario: Agent read through the real gateway
- **GIVEN** an agent authenticated by Herd’s existing local kernel identity and exact central and node-local grants
- **WHEN** it requests the selected inventory resource through the real Herd gateway
- **THEN** Herd binds the existing authenticated agent principal to the remote request
- **AND** the request succeeds only for the enrolled node and exact granted resource

#### Scenario: Deny wrong node or resource
- **GIVEN** a request names a node other than the authenticated node, or a resource outside either exact grant
- **WHEN** Herd or the node evaluates the request
- **THEN** the request is denied before the inventory adapter runs
- **AND** the denial records the expected and presented binding metadata without sensitive source data

#### Scenario: Deny unknown or duplicate fields and caller-supplied identity
- **GIVEN** a request contains an unknown field, duplicate JSON key, or attempts to supply/override the originating agent principal
- **WHEN** the versioned request is validated
- **THEN** the request is rejected before authorization or adapter execution
- **AND** no caller-provided identity is accepted as an authenticated principal

#### Scenario: Deny invalid credentials and expired request
- **GIVEN** the node certificate is expired, revoked or unmapped, or the request deadline has elapsed
- **WHEN** transport admission or request admission occurs
- **THEN** the request is denied and no source read starts
- **AND** Herd reports unavailable or unknown rather than healthy

#### Scenario: Enforce deadline and bounded payload
- **GIVEN** a request or result exceeds its reviewed byte limit, or the read exceeds its configured deadline
- **WHEN** the gateway or node processes it
- **THEN** the body is rejected or the operation is cancelled at the boundary
- **AND** the outcome is recorded as denied, timed out or indeterminate without an automatic retry

#### Scenario: Replay cannot refresh evidence
- **GIVEN** an admitted request identifier and content digest have already produced a result
- **WHEN** the same request is replayed
- **THEN** the node does not execute the source read again
- **AND** any returned receipt preserves its original timestamp and freshness
- **AND** a duplicate identifier with different content is denied

#### Scenario: Revoked or expired replay cannot disclose cached evidence
- **GIVEN** a previous receipt exists but a central or local grant is now missing, the certificate is revoked/expired, or the request deadline has elapsed
- **WHEN** the same request is replayed
- **THEN** current admission denies the replay without returning cached sample data or executing the source read

#### Scenario: Stale or saturated state denies continuous operation
- **GIVEN** the source sample is stale, or bounded pending, replay or receipt state reaches its configured capacity
- **WHEN** a caller requests a current observation or another request is admitted
- **THEN** stale evidence is surfaced as stale/unknown and never as fresh
- **AND** saturation is explicit and admission fails closed without evicting valid replay reservations
- **AND** expired node-read receipts may release capacity only after the original capability deadline, with a matching persisted request fingerprint; live or legacy reservations remain protected
- **AND** legacy EdgeBatch ingestion retains its separate 8,192 remembered-ID fail-closed bound

#### Scenario: No broader service or actuation access
- **GIVEN** a request targets an application API, Home Assistant, a command, mutation, arbitrary path or arbitrary endpoint
- **WHEN** the candidate validates its request
- **THEN** it rejects the request because it is outside the selected host/systemd/container inventory read surface
- **AND** it invokes no service API, connector, shell or mutation path


#### Scenario: Operator asks about several nodes
- **WHEN** an operator asks Suricata about resources of multiple named nodes
- **THEN** the model-facing ReadNodeInventory tool binds the fixed capability/resource and issues independent exact node reads
- **AND** each result retains its node, sample time and explicit unavailable/denied outcome
- **AND** an enrolled host-only node may have an empty runtime selection without invented services

#### Scenario: Resident client reconnects
- **WHEN** the supervised resident node client loses its gateway or current policy
- **THEN** it waits with bounded backoff and never replays an expired request
- **AND** current protected configuration, credential bytes and local permissions are checked again on subsequent cycles
- **AND** restarting the client preserves durable replay reservations
