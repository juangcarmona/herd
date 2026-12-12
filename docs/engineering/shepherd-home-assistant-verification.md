# Shepherd Home Assistant read qualification

The owner approved PR #17's nine-artifact contract and authorized local ProductShape
apply and implementation on 2026-12-12. ProductShape dry-run/apply materialized those
artifacts without modifying existing product IDs. OpenSpec consumes genuine current
canonical citations. This receipt distinguishes that decision from runtime grants,
source integration, deployment and a live Home Assistant response.

## Implemented candidate

Two manifest-selected typed tools use strict gateway arguments, independent grants,
per-node selected entity sets, broker-only credentials and a bounded read-only
Home Assistant adapter. Source assignments resolve entity-area overrides, identity
ambiguity and missing data. State reads retain source timestamp meaning and never
silently replace unavailable state with an old cache. Existing agents, cached
capabilities and the original operational skill pin remain compatible.

The default runtime manifest/policy, live connection and inference service are not
changed. Aspire forwards configured credential references only to the gateway;
container launchers retain their sanitized environment.

## Verified implementation

The complete `OPENSPEC_TELEMETRY=0 ./run/check.sh` gate passed against implementation
revision `39141760d7e0e20005b55c8029ee4159815bcb2d`: build has zero warnings/errors,
306 .NET assertions and 102 Python tests pass. The Python suite includes fourteen
new focused integration tests. Skills, architecture, product, OpenSpec and secret
checks pass; all 27 product citations are current. Existing product warnings are
distinct from validation errors.

A real AgentHost/MAF/gateway journey uses fake inference and an owned loopback
Home Assistant HTTP/WebSocket server. The natural-language question contains no
entity ID; discovery returns one assigned sensor, then state retrieval supplies
its value/unit. Model requests and agent output contain no source credential.
Other cases cover entity-area overrides, ambiguity, unassigned sensors, partial
classification, denial before source access, missing credentials, malformed and
oversized replies, redirect refusal, unavailable states, missing units/timestamps,
cancellation, bounded truncation, invalid configuration and untrusted source data.

An independent adversarial review in a separate checkout inspected the complete
implementation/security diff at that revision and found no blocking defects.
It independently passed the real-MAF journey, denial-before-source-access and
redirect-refusal tests, plus product/specification, citation, skill and diff checks.
Its minor configuration-documentation finding was corrected: legacy reads accept
no arguments, while focused reads accept their strict typed arguments. Default
manifests, live grants and package pins remain unchanged. Current-head CI is a
separate PR integration check, not evidence of live source qualification.

One early test exposed JSON-string wrapping of tool output. The new tools return
structured JSON directly; the journey now verifies the model receives structured
discovery and state evidence. Legacy tools retain their compatibility behavior.

## Remaining live acceptance

Actual Home Assistant credentials, selected entity scope, source transport and live
promotion require operator provisioning/authorization. No actual Home Assistant
API authentication, real-model sensor response or physical sample freshness is
certified by the synthetic tests. The earlier Aspire MCP trace/structured-log TLS
failure remains separate; no certificate or infrastructure setting was changed.
