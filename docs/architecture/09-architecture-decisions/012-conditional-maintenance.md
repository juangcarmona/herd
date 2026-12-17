<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-CONDITIONAL-MAINTENANCE" digest="sha256:587951fe3807efcc60df557c41e1fbe95b9e321cf8c387f543a5e7bcf6f58aef" -->
<!-- pdac:cite id="UC-CONDITIONAL-MAINTENANCE" digest="sha256:b433ab3b7a0c0435abf322affa697748b4b1bfe2e388105e946d3d3a33e7d8d6" -->
<!-- pdac:cite id="BR-CONDITIONAL-CLEANUP" digest="sha256:3e95eb0ae7b5c9510df50c64c41f53e2467ae1057f0d51ee03e9c52b0949b709" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

# ADR 012: Conditional host maintenance with a deterministic Castor

- Status: accepted for the owner-approved source increment; runtime qualification is separate
- Date: 2026-12-17
- Supersedes: ADR 006 only for the explicit temporary-cleanup exception below

## Context

The owner wants timely host pressure detection without routine model calls, and cleanup only when it is needed. The previous baseline permits synthetic actuation only. On 2026-12-17 the owner requested implementation and a supervised real incident cycle; CHG-CONDITIONAL-MAINTENANCE records the approved product delta and local apply.

## Decision

Use a trusted local one-minute monitor with no model or network collection. New or worsening incidents can invoke the existing bounded Suri assessment with durable deduplication and cooldown. Keep daily Suri summaries and move the independent network collector to thirty minutes.

Introduce an isolated Castor AgentHost identity with only independently granted `maintenance.temp.plan` and `maintenance.temp.cleanup` for `bastion` / `temporary-files`. A deterministic endpoint performs this bounded flow without a cleanup model call. The gateway derives the principal from kernel transport; caller-supplied names, commands, paths and model text cannot authorize an effect.

A fixed operator-side helper owns private policy, candidate validation and descriptor-anchored bounded deletion. Policy binds exact generated-temporary roots, ownership, retention and finite limits. Fresh pressure is required; active, ambiguous, unapproved and unsafe candidates remain untouched. Plan ownership binds to the admitted execution. Retain actual effects, partial failure, remaining pressure and explicit uncertainty. Do not retry uncertain possible effects blindly.

Telegram uses the existing paired group and sends receipt-derived intervention, error or recovery notices with durable deduplication. No inbound Telegram commands, broader grants, model-server changes, Docker cleanup or worktree deletion are introduced. Agents cannot read policy or Telegram credentials.

## Alternatives

A six-hour unconditional task would do unnecessary work and react slowly to pressure. Repeated full collection or model assessment would add avoidable load. A generic shell capability or model-chosen cleanup path would expand authority beyond the approved action. The chosen monitor separates inexpensive detection, bounded interpretation and deterministic execution.

## Consequences

This narrowly supersedes ADR 006's prohibition on registering real cleanup. Its evidence classes, synthetic test path, default-deny grants and restrictions on other real operations remain in force. Cleanup eligibility is not established by age or low free space alone. Generated files may still be in use. A bounded pass can leave pressure unresolved; report the actual result.

Activation requires an exact reviewed release, private policy, independently configured grants, current root inventory and recovery preparation. Disabling the monitor and revoking maintenance grants stops new operations. Restoring timer/runtime configuration cannot restore deleted files; only approved disposable generated output is eligible. See the [runbook](../../operations/conditional-maintenance.md).


## Operator conversation integration (2026-12-17)

The owner requested repair of the disconnected Owl/Castor experience.
`CHG-CHAT-BASTION-MAINTENANCE` adds a fixed proposal and an explicit trusted-operator
confirmation card. Model output can propose, never confirm. Confirmation queues
one durable native Castor turn; its worker bypasses inference and requests fixed
plan/cleanup through kernel-authenticated transport. The gateway derives the
conversation result from its own adapter receipts. Generic worker completion
cannot claim successful maintenance. Duplicate decisions reuse existing work;
interrupted possible effects remain uncertain. Independent grants, candidate
policy and all exclusions above remain unchanged. Other nodes stay read-only.
