---
id: CHG-TASK-CARDS
type: product-change
title: 'Follow agent requests through a shared task card'
status: applied
base-revision: 'c43f55c711de091967b55fd66db430cdfb94e160'
operations:
  add:
    - FR-REQUEST-TRACKING
  modify:
    - UC-CONSULT-AGENT
  remove: []
unaffected:
  - id: QR-AGENT-ISOLATION
    cause: UC-CONSULT-AGENT
    relationship: applies-to
    digest: sha256:ddefada830b71519b4ffe91c352e36b9fd74f750f677c26e11add53784cc00c2
    cause-digest: sha256:b61a315d8a7ad582ae248357a06053ac2b3f2673afcf304aa07bf3387e08f538
    reason: Kernel identity, network isolation and protected filesystem denial are unchanged; history is exchanged only through the existing authenticated gateway.
  - id: FR-BOUNDED-ASSESSMENT
    cause: UC-CONSULT-AGENT
    relationship: derived-from
    digest: sha256:d069f6151acff8e1b38ea6a0608c0f6f7674a3a1be844be60ab37733e6cf4da7
    cause-digest: sha256:b61a315d8a7ad582ae248357a06053ac2b3f2673afcf304aa07bf3387e08f538
    reason: Assessments retain their existing budgets and explicit failure contract; retaining public results changes neither model nor tool admission.
  - id: JRN-ASSESS-INFRASTRUCTURE
    cause: UC-CONSULT-AGENT
    relationship: steps[].use-case
    digest: sha256:a4fe5373f48e80a959468e0b69724c1f7ec7fb5b5b3a2e779b4a61e91a0f622c
    cause-digest: sha256:b61a315d8a7ad582ae248357a06053ac2b3f2673afcf304aa07bf3387e08f538
    reason: The same specialist assessment journey remains; the task card exposes its existing steps and retained result without adding an automated operation.
---

## Problem

Operators cannot follow an individual query and a collaborative investigation in
one history. Answers, execution events and usage compete for attention, and a
short conclusion cannot carry a complete agenda or sensor table.

## Intended Product Outcome

Every operator request has a consistent card showing its recorded activity,
public result, missing data, evidence and usage. The operator workspace lists
individual and collaborative requests together. Completed individual queries
survive reload and restart as private operator product data, separately from
telemetry and model reasoning. Existing independent assessments stay independent.

## Rationale

On 2026-12-14 the owner approved the interactive task-card proposal and instructed
implementation with "Me gusta, dale". This authorizes this Product Change and its
local apply. It covers shared operator history and presentation, without changing
agent permissions, model infrastructure or household integration activation.

## Affected Product Areas

Specialist consoles, the trusted-LAN operator workspace and bounded public history.

## Open Questions

None for this increment. Household tools still require their existing activation.

## Product Acceptance

Operators can recover a submitted individual question and response after reload
and restart, see it alongside investigations, and inspect actual recorded events.
Failures and interrupted work remain distinct from a returned response. Results
support readable tables, lists and code, with a short conclusion above optional
detail. Model text never executes as HTML. Missing measurements stay unknown.

## Out of Scope

Semantic conversation memory, new agent capabilities, automatic retries, external
publication, new remote deployments and real household connector activation.
