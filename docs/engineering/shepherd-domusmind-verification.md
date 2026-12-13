# Shepherd DomusMind verification and remaining acceptance

Evidence date: 2026-12-13. Work is isolated on `feat/shepherd-domus-agenda` from
Herd main `c8f3f291cd9b43f3166176e3c5c396cb235d01da`. The primary checkout's
untracked attachments and the active runtime were preserved. No subagents were
launched and no retired toolkit was loaded.

## Implemented and locally verified

- Exact peer-authenticated gateway policy and connection binding; only two typed
  selected-child reads, fixed HTTPS MCP endpoints and no model-selected identity.
- Private token bindings, expiry, refresh rotation, scope rejection, TLS validation,
  selected-member projection and metadata-only receipts. Old reads cannot replay
  family content after revocation.
- Private PKCE preparation/exchange with exact reviewed actor/policy, resource,
  redirect, one-use state, S256 and adult-exported selected-child grant receipt.
  The helper has no human-password fallback or runtime activation operation.
- Nineteen isolated HTTPS MCP/OAuth/gateway tests, including a real isolated
  AgentHost/MAF journey with fake inference; nine private enrollment boundary tests.
  Fixtures test denied writes, cross-household/member scope, expired/revoked access,
  rotation, TLS rejection, redirects, malformed/oversized results, missing timezone
  authority, privacy of persisted data and successful empty versus failure results.
- The initial complete `./run/check.sh` passed at implementation `5a205f9`: 156 compatibility checks, 120 platform assertions,
  72 collaboration assertions, 56 collector tests, 124 other Python tests and
  the 18-skill/70-file pinned catalog. Product validation has zero errors and 16
  existing warnings. The tightened HTTP-revocation assertion also passed separately. After self-review, all 28 connector/enrollment tests passed again with Git-storage rejection and all-day end-date regressions.
- NuGet reported no known vulnerable packages in the Core dependency graph at the
  time of this check. This is a bounded dependency assessment, not proof of absence.

The fixture's household zone is an explicitly synthetic preference. It does not
establish a real household timezone decision. No actual household name, event,
credential, raw prompt or delegated token enters this evidence.

## Self-review fixes and preventive evidence

Self-review found two consequential gaps in the initial candidate: private file
permissions alone did not prevent tokens being placed under Git, and an all-day
end date could be included in the following day. The connector and enrollment
helper now reject Git ancestors, enrollment is restricted to its dedicated token
file, and all-day event end dates are exclusive. Three focused regressions join
the existing fail-closed repository gate. This is self-review and does not replace
independent approval. Final CI and image receipts must bind the corrected head.

## Prepared; not activated

Private inactive connection, gate plan, candidate runtime template and preflight
receipt were prepared on Bastion. A private review-only Compose overlay and blocker
receipt were staged in Node Home's existing DomusMind service directory. Neither
operation changed a service, certificate, credential, policy grant or active
runtime configuration. There is no populated token file or actual adult consent.

Preflight confirmed deployed v0.3.0-beta.3, failed verified HTTPS at the configured
application port, and refused connection at port 443. Application publication was
not explicitly bound to a private interface. No MCP OAuth issuer/resource/client/
redirect or signing/encryption certificate environment configuration was observed;
persistent Data Protection state is not an OAuth certificate qualification.
This is scoped inspection, not proof about every potential proxy or network path.

The exact DomusMind PR #225 merge contract was inspected, including issue #387 and
its explicit unresolved household timezone source. DomusMind's MCP Product Change
is still draft and the OAuth ADR proposed. Herd's companion proposal is draft and
unapplied. There is no invented owner approval, consent or baseline exemption.

## Separate pending gates

Hosted CI must be checked on the actual PR head. Independent adversarial review
is required before merge. The owner prohibited subagents, so a self-review is not
reported as independent acceptance. No merge is performed while review is pending.

A native candidate image/container qualification, deployed connector revision,
accepted product/timezone decisions, supervised secure activation, actual adult
consent, bounded real Shepherd agenda read and actual consent revocation require
their own evidence. Image and container outcomes, if subsequently qualified, are
recorded separately in the PR and private receipts; none activates the connector.

DomusMind issue #387 remains open. The next steps and private enrollment channel
are in [the operator runbook](../operations/shepherd-domusmind.md). Real read and
revocation have not been performed because the listed product, transport, OAuth,
timezone and consent prerequisites remain incomplete.
