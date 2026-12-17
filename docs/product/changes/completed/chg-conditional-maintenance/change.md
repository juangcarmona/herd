---
id: CHG-CONDITIONAL-MAINTENANCE
type: product-change
title: Conditional Bastion maintenance with verified outcomes
status: applied
base-revision: f22fa1224c65b19a57f920e94ce673fe2d436210
operations:
  add:
  - BR-CONDITIONAL-CLEANUP
  - UC-CONDITIONAL-MAINTENANCE
  - FR-CONDITIONAL-MAINTENANCE
  modify:
  - CON-NO-REAL-MUTATION
  - BC-EXECUTION
  remove: []
unaffected:
- scope: product
  cause: CON-NO-REAL-MUTATION
  relationship: applies-to
  cause-digest: sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4
  reason: Only the explicitly governed temporary-maintenance use case gains a real-action
    exception. Existing household reads, conversations, inference, provider and other
    infrastructure contracts retain their authority and behavior.
- id: TERM-EXECUTION
  cause: BC-EXECUTION
  relationship: defined-in
  digest: sha256:06e4fdec29b741bc920251a30ff552267964a743034f0987ce87c29d0dd914eb
  cause-digest: sha256:c036d1b7b04ff7a51626ba784707e6bcdada8ec23ad5fb4df603997a3795e447
  reason: The existing bounded-execution and explicitly checked-result definitions
    also apply to deterministic maintenance without changing their meaning or evidence
    standard.
- id: TERM-VERIFIED-RESULT
  cause: BC-EXECUTION
  relationship: defined-in
  digest: sha256:cd9a327c1bacceb3c9811559a31d719c5a31302a012f9c8583c5dcf7ebb70b71
  cause-digest: sha256:c036d1b7b04ff7a51626ba784707e6bcdada8ec23ad5fb4df603997a3795e447
  reason: The existing bounded-execution and explicitly checked-result definitions
    also apply to deterministic maintenance without changing their meaning or evidence
    standard.
---

## Problem

A daily assessment discovers resource pressure late. Frequent full collection and model calls add work while the operator still has to identify and remove expired temporary output manually. A timed cleanup alone would run even when no cleanup is needed.

## Intended Product Outcome

Observe local pressure cheaply, consult Suri for new or worsening incidents, and run Castor only when actual pressure and independently authorized expired temporary candidates coincide. Preserve bounded, auditable execution and send verified outcomes to the existing paired Telegram group.

## Rationale

On 2026-12-17 the owner requested implementation of the explained proposal with “Dale. Si lo implementas ahora, visto los inodos, debería recorrer el ciclo entero”. This approves the bounded product increment and local apply, plus supervised activation and one real end-to-end incident cycle under the narrow initial policy. Reported inode pressure motivates fresh measurement; it does not prove any file is disposable or that cleanup will fully resolve the incident. Source approval, verified implementation, runtime activation and observed acceptance remain separate.

## Affected Product Areas

Host observation, conditional specialist assessment, bounded temporary-file maintenance and operator notifications. The no-real-mutation constraint gains one explicit exception; read-only household routines retain their existing contract.

## Open Questions

Additional cleanup roots, retention changes and broader repairs require a later explicit policy decision. This increment does not infer them from available disk space.

## Product Acceptance

An ordinary local tick makes no model request or cleanup. New or worsening pressure admits a bounded Suri assessment. Only eligible expired generated temporary files within independent policy can enter a Castor execution. Retained outcomes identify actual deletions, remaining pressure, denied candidates and notification delivery. Repeated unchanged incidents do not cause repeated model calls, blind cleanup or duplicate success claims.

## Out of Scope

Generic shell tools, model-selected paths or permissions, Docker pruning, worktree deletion, operator configuration/history deletion, household writes, provider changes, inference reconfiguration, remote deployment and automatic service repair. Castor uses a separately isolated identity and two exact independently granted maintenance operations; broader administrative capabilities remain excluded.
