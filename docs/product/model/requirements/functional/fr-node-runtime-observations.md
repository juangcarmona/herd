---
id: FR-NODE-RUNTIME-OBSERVATIONS
type: functional-requirement
title: Preserve node, runtime and evidence scope in infrastructure reads
status: draft
derived-from:
  - UC-NODE-RUNTIME-OBSERVATIONS
verification:
  - scenario: An authorized read returns only the addressed node and selected runtime instances.
  - scenario: Missing central or local grants deny the read without sampling.
  - scenario: Production and development instances of one service retain separate identities.
  - scenario: Unavailable runtime evidence is unknown and a replay preserves original sample age.
uses-terms:
  - TERM-OBSERVATION
---

## Requirement

Herd MUST obtain remote host and selected runtime observations only from an
independently enrolled node and only when both the caller's central grant and the
node's independent local policy permit the exact target and read. Caller or model
text MUST NOT create grants or substitute another node's identity.

Each runtime observation MUST distinguish the logical service, deployment instance,
node, known execution mechanism and evidence source. Unknown runtime types MUST
remain unknown until observed. Observations MUST retain their original source
time and freshness. A heartbeat or repeated receipt MUST NOT make old evidence
current, and unavailable sources MUST NOT become healthy/empty inventory.

Reads MUST remain bounded and observational. Runtime existence or running state
MUST NOT imply application readiness, eligible delivery capacity, a successful
device operation or a passed project quality gate. Application business data and
mutations require their own independently authorized contracts.

## Rationale

Operators need an accurate view of several machines and coexisting service
instances. Preserving identity, provenance and separate authority lets agents
reason about infrastructure without receiving broad machine access or inventing
application-level conclusions from process state.
