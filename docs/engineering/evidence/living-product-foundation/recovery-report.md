# Recovery report: herd-baseline

Generated 2026-12-10T14:21:47.749Z by ProductShape 0.26.1. This report and every file in this session directory are generated, non-canonical material.

## Non-acceptance statement

Nothing in this session is accepted product knowledge. Every candidate lives under `docs/product/changes/active/chg-initial/proposed/` as part of `CHG-INITIAL`, carries status `draft`, and enters the model only after overlay validation, human product approval and explicit apply on a working branch; a human merge of the reviewed result then accepts the baseline. The accepted model was not modified: verified.

## Scope

Recover the existing bounded agent baseline at 6861b65; new collaborative behavior remains a separate proposal.
- Roots: .
- Include: README.md, AGENTS.md, docs/operations/status.md, src/Herd.Contracts/Contracts.cs, src/Herd.Core/Gateway.cs, src/Herd.Core/Admission.cs, src/Herd.Core/Transport.cs, src/Herd.Core/State.cs, src/Herd.Core/Adapters.cs, src/Herd.Core/AgentCatalog.cs, src/Herd.Core/Telemetry.cs, src/Herd.AgentHost/Program.cs, tests/Herd.Platform.Tests/Program.cs
- Forbidden (never read): **/*.key, **/*.pem, **/.env, **/.env*, **/.env.*, **/bin/**, **/id_rsa*, **/obj/**, **/secrets/**, .state/**
- Secondary evidence policy: code yes, tests yes, issues no, commit history no, external no

## Sources

| Status | Count |
| --- | --- |
| pending | 0 |
| processed | 15 |
| stale | 0 |
| missing | 0 |
| excluded | 0 |
| total | 15 |

## External and user-provided evidence

- E-0014 (external-file, authorised via user): Existing architecture building blocks, docs/architecture/05-building-block-view/README.md, hashed, status processed
- E-0015 (external-file, authorised via user): Historical container qualification receipt, docs/operations/aspire-container-verification.json, hashed, status processed

## Candidate artifacts

40 candidate(s) under `docs/product/changes/active/chg-initial/proposed/`:

| Kind | Count |
| --- | --- |
| actor | 8 |
| bounded-context | 6 |
| business-rule | 6 |
| constraint | 3 |
| domain-term | 6 |
| functional-requirement | 3 |
| journey | 2 |
| quality-requirement | 1 |
| structured-behaviour | 1 |
| use-case | 4 |

Family probe results:

- actor: candidates
- journey: candidates
- use-case: candidates
- business-rule: candidates
- domain-term: candidates
- bounded-context: candidates
- functional-requirement: candidates
- quality-requirement: candidates
- constraint: candidates
- structured-behaviour: candidates

## Provenance mapping

- ACT-EDGE-RUNTIME (actor, confidence high): E-0003
- ACT-ENGINEERING-MAINTAINER (actor, confidence high): E-0003
- ACT-HUMAN-OPERATOR (actor, confidence high): E-0003
- ACT-INFERENCE-PROVIDER (actor, confidence high): E-0003
- ACT-INFRASTRUCTURE-OBSERVER (actor, confidence high): E-0003
- ACT-INFRASTRUCTURE-OWNER (actor, confidence high): E-0003
- ACT-SECURITY-ADMINISTRATOR (actor, confidence high): E-0003
- ACT-SPECIALIZED-AGENT (actor, confidence high): E-0003
- SB-DENY-UNGRANTED-READ (structured-behaviour, confidence high): E-0009, E-0013
- BR-BOUNDED-EXECUTION (business-rule, confidence high): E-0010
- BR-DEFINITION-NO-GRANTS (business-rule, confidence high): E-0008
- BR-EVIDENCE-PROVENANCE (business-rule, confidence high): E-0006
- BR-EXACT-GRANTS (business-rule, confidence high): E-0001, E-0009
- BR-INFERENCE-ADMISSION (business-rule, confidence high): E-0007
- BR-KERNEL-IDENTITY (business-rule, confidence high): E-0001, E-0012
- BC-AGENT-MANAGEMENT (bounded-context, confidence high): E-0014
- BC-EXECUTION (bounded-context, confidence high): E-0014
- BC-INFERENCE-MANAGEMENT (bounded-context, confidence high): E-0014
- BC-INFRASTRUCTURE-OBSERVABILITY (bounded-context, confidence high): E-0014
- BC-OPERATOR-EXPERIENCE (bounded-context, confidence high): E-0014
- BC-POLICY-ENFORCEMENT (bounded-context, confidence high): E-0014
- TERM-AGENT-INSTANCE (domain-term, confidence high): E-0005
- TERM-AGENT-TYPE (domain-term, confidence high): E-0005
- TERM-CAPABILITY-GRANT (domain-term, confidence high): E-0005
- TERM-EXECUTION (domain-term, confidence high): E-0005
- TERM-OBSERVATION (domain-term, confidence high): E-0005
- TERM-VERIFIED-RESULT (domain-term, confidence high): E-0005
- JRN-ASSESS-INFRASTRUCTURE (journey, confidence high): E-0002, E-0003
- JRN-EVOLVE-AGENT-DEFINITION (journey, confidence high): E-0003
- CON-INFRASTRUCTURE-INDEPENDENCE (constraint, confidence high): E-0001, E-0003
- CON-NO-REAL-MUTATION (constraint, confidence high): E-0001, E-0003
- CON-TRUSTED-LAN-BASELINE (constraint, confidence high): E-0003
- FR-BOUNDED-ASSESSMENT (functional-requirement, confidence high): E-0004, E-0010, E-0013
- FR-PRIVATE-DEFINITIONS (functional-requirement, confidence high): E-0008, E-0013
- FR-PRIVATE-TELEMETRY (functional-requirement, confidence high): E-0011, E-0013
- QR-AGENT-ISOLATION (quality-requirement, confidence high): E-0003, E-0015
- UC-CONSULT-AGENT (use-case, confidence high): E-0002, E-0004
- UC-EDIT-AGENT-DEFINITION (use-case, confidence high): E-0002, E-0008
- UC-INSPECT-EXECUTION (use-case, confidence high): E-0011
- UC-READ-OBSERVATIONS (use-case, confidence high): E-0006, E-0009

## Contradictions

None recorded.

## Questions

None recorded.

## Leads

None recorded.

## Validation

Last run 2026-12-10T14:21:47.049Z: 0 error(s), 11 warning(s).

No low-confidence candidates reported.

## Completion

Complete: yes

- sourcesClassified: met
- leadsResolved: met
- questionsResolved: met
- familiesProbed: met
- duplicatesReconciled: met
- validationPasses: met
- validationFresh: met
- noStaleEvidence: met
- lowConfidenceReported: met
- modelUntouched: met
- outputOnlyChgInitial: met

## Where the output lives

`docs/product/changes/active/chg-initial/` holds `change.md` and the proposed candidates. Review happens there; this session directory (`.product/generated/recovery/herd-baseline/`) is bookkeeping and safe to regenerate.
