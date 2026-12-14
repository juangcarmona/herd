---
id: CHG-SOFT-RESPONSE-LENGTH
type: product-change
title: Prefer concise answers without default token caps
status: applied
base-revision: 23a55d0cddc4d0a30e764af858c3cfd8041371ec
operations:
  add: [FR-RESPONSE-BREVITY]
  modify: [BR-DELEGATION-BUDGET]
  remove: []
unaffected:
  - id: FR-SHARED-INVESTIGATION-BUDGET
    cause: BR-DELEGATION-BUDGET
    relationship: derived-from
    digest: sha256:5aa678e7f5161b2491096ebeba4a57ce356a0704593b0b57f7be5223768264c5
    cause-digest: sha256:39663cb016cec81260079fc237e8f7b7ef9b4a0c6e0af72e58692d6695fc18f7
    reason: This existing flow still consumes its configured shared allowance and cannot reset it; making token ceilings optional preserves deadline, call, depth and cancellation behavior.
  - id: SB-PARENT-BUDGET
    cause: BR-DELEGATION-BUDGET
    relationship: illustrates
    digest: sha256:d4daba74e1e5e322127bee724d6a8474def36c379a10c414ce3e60de13f82a4a
    cause-digest: sha256:39663cb016cec81260079fc237e8f7b7ef9b4a0c6e0af72e58692d6695fc18f7
    reason: This existing flow still consumes its configured shared allowance and cannot reset it; making token ceilings optional preserves deadline, call, depth and cancellation behavior.
  - id: UC-CANCEL-INVESTIGATION
    cause: BR-DELEGATION-BUDGET
    relationship: governed-by
    digest: sha256:b1f2ddfc2e62d207f09ff851dcf89640b88c75c165394195b2260ec9d6194390
    cause-digest: sha256:39663cb016cec81260079fc237e8f7b7ef9b4a0c6e0af72e58692d6695fc18f7
    reason: This existing flow still consumes its configured shared allowance and cannot reset it; making token ceilings optional preserves deadline, call, depth and cancellation behavior.
  - id: UC-COLLABORATIVE-INVESTIGATION
    cause: BR-DELEGATION-BUDGET
    relationship: governed-by
    digest: sha256:3d1df3468390fe429999ed4e8312db58a2170183138192724f987f234f7fbfa2
    cause-digest: sha256:39663cb016cec81260079fc237e8f7b7ef9b4a0c6e0af72e58692d6695fc18f7
    reason: This existing flow still consumes its configured shared allowance and cannot reset it; making token ceilings optional preserves deadline, call, depth and cancellation behavior.
---

## Problem

Hawk's real VPN investigation read authorized evidence but failed during synthesis with model-output-limit. Concision targets also reject otherwise complete summaries and details.

## Intended Product Outcome

Local agents aim for concise useful responses without default generation or aggregate token ceilings. Complete answers beyond presentation targets remain valid inside the finite transport and history envelopes.

## Rationale

The owner explicitly requested this change and its implementation on 2026-12-14: "Que falle porque hablan demasiado es un error" and "quitemos esos límites". The owner explained that inference runs on their own GPU without provider token charges. This authorizes this Product Change and local apply; merge, deployment and real-model acceptance remain separate facts.

## Affected Product Areas

Individual assessments, the Hawk–Spider investigation and operator-managed token settings.

## Open Questions

None for this increment.

## Product Acceptance

A complete answer above the preferred presentation length is retained. Default local requests have no generation token fields. Exact tool permissions, deadlines and model/tool-call limits still apply. Explicit old token ceilings remain supported.

## Out of Scope

Model-server lifecycle, remote access, VPN repair, permission expansion, household writes and unattended activation.
