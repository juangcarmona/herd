---
id: CHG-INITIAL
type: product-change
title: Recover Herd product baseline from existing implementation
status: applied
base-revision: 6861b65ec0f5f57394411abfb03f099e7f44384d
operations:
  add:
    - ACT-INFRASTRUCTURE-OWNER
    - ACT-HUMAN-OPERATOR
    - ACT-SECURITY-ADMINISTRATOR
    - ACT-SPECIALIZED-AGENT
    - ACT-INFRASTRUCTURE-OBSERVER
    - ACT-EDGE-RUNTIME
    - ACT-INFERENCE-PROVIDER
    - ACT-ENGINEERING-MAINTAINER
    - BC-AGENT-MANAGEMENT
    - BC-POLICY-ENFORCEMENT
    - BC-INFRASTRUCTURE-OBSERVABILITY
    - BC-INFERENCE-MANAGEMENT
    - BC-EXECUTION
    - BC-OPERATOR-EXPERIENCE
    - TERM-AGENT-TYPE
    - TERM-AGENT-INSTANCE
    - TERM-CAPABILITY-GRANT
    - TERM-OBSERVATION
    - TERM-EXECUTION
    - TERM-VERIFIED-RESULT
    - BR-KERNEL-IDENTITY
    - BR-EXACT-GRANTS
    - BR-BOUNDED-EXECUTION
    - BR-INFERENCE-ADMISSION
    - BR-EVIDENCE-PROVENANCE
    - BR-DEFINITION-NO-GRANTS
    - UC-CONSULT-AGENT
    - UC-EDIT-AGENT-DEFINITION
    - UC-READ-OBSERVATIONS
    - UC-INSPECT-EXECUTION
    - JRN-ASSESS-INFRASTRUCTURE
    - JRN-EVOLVE-AGENT-DEFINITION
    - CON-NO-REAL-MUTATION
    - CON-INFRASTRUCTURE-INDEPENDENCE
    - CON-TRUSTED-LAN-BASELINE
    - FR-BOUNDED-ASSESSMENT
    - FR-PRIVATE-DEFINITIONS
    - FR-PRIVATE-TELEMETRY
    - QR-AGENT-ISOLATION
    - SB-DENY-UNGRANTED-READ
  modify: []
  remove: []
unaffected:
  - scope: product
    cause: CON-INFRASTRUCTURE-INDEPENDENCE
    relationship: applies-to
    cause-digest: sha256:ff69f3f7c95a39b0623a28368de9e4da8d3c3baa1260315327bbbbeda432608d
    reason: Initial model is empty. The owner-approved recovered constraint applies
      product-wide; there are no existing canonical artifacts to modify. The
      complete added baseline retains this constraint without authorizing
      runtime changes.
  - scope: product
    cause: CON-NO-REAL-MUTATION
    relationship: applies-to
    cause-digest: sha256:f439a5bf35c47e753e7f50f7992751536f82473a48bbfa88ea2f5736b87f0b55
    reason: Initial model is empty. The owner-approved recovered constraint applies
      product-wide; there are no existing canonical artifacts to modify. The
      complete added baseline retains this constraint without authorizing
      runtime changes.
  - scope: product
    cause: CON-TRUSTED-LAN-BASELINE
    relationship: applies-to
    cause-digest: sha256:ae421f6e31b55f441012cb43451862d43e583eedc0e6c2ad1debf0efa7e1c068
    reason: Initial model is empty. The owner-approved recovered constraint applies
      product-wide; there are no existing canonical artifacts to modify. The
      complete added baseline retains this constraint without authorizing
      runtime changes.
---
## Problem

Herd has implemented security and operator workflows but no accepted canonical product definition. Code and historical receipts cannot establish product approval.

## Intended Product Outcome

Reviewable recovered candidates with source provenance; the accepted model remains empty until human approval, explicit apply and merge.

## Rationale

The owner requested a living product developed through Lighthouse while preserving functional software and the current security boundary.

## Affected Product Areas

See the explicit artifact operations above. The owner direction is summarized in docs/engineering/herd-direction.md; the raw instruction document remains outside the repository.

## Open Questions

None for local apply. The owner approved the forty recovered artifacts and explicitly authorized local apply in this chat on 2026-12-10. Merge and production acceptance remain separate.

## Product Acceptance

The owner approved CHG-INITIAL’s forty recovered artifacts and explicitly authorized local apply on 2026-12-10 after the two-decision request. See docs/engineering/product-decisions.md. The approval covers the existing proposed artifact bytes; it does not approve the entire collaborative evolution draft. Apply, merge, implementation and deployment remain separate.

## Out of Scope

No merge, deployment, live model qualification, remote installation or real mutation. The broad collaboration draft remains outside this initial baseline approval.
