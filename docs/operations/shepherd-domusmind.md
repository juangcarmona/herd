# Shepherd and the selected-child DomusMind agenda

This opt-in connector is an implementation candidate. No code change, package
installation, beta.3 deployment or prepared overlay establishes live acceptance.
The original checkout and active runtime are preserved.

## Prerequisites and observed blockers

The read-only preflight on 2026-12-13 confirmed the deployed DomusMind image is
v0.3.0-beta.3. At the configured Node Home address, HTTPS verification failed on
the published application port and no service accepted connections on port 443.
The application publication is not explicitly bound to a private interface.
This does not certify external reachability or the absence of another proxy.

At initial inspection no OAuth client/certificate settings or live consent were
configured. The owner approved the narrow contracts, limited in-process OAuth
pilot and Europe/Madrid on 2026-12-13; both native product changes are applied in
review branches. The broader MCP/write proposal remains draft. See the
[single coordinated activation plan](https://github.com/juangcarmona/domusmind/pull/390)
for actual evidence, responsibilities and rollback across both repositories.

1. Verify the approved official zone is actually persisted in DomusMind's
   manager-authorized household settings. Owner approval alone is not that proof.
2. Select a stable HTTPS issuer/resource and a private HTTPS Herd callback URI.
   Verify DNS, normal certificate-chain/hostname validation from both Bastion and
   the adult's device, and exact LAN/VPN exposure. No TLS bypass is supported.
3. Provision separate persistent signing/encryption certificates with protected
   private keys outside containers' writable layers; verify permissions, mounts,
   validity, restart persistence and recovery. Keep credentials outside Git/logs.
4. Review the [inactive Compose overlay](../../deployments/domusmind/compose.readonly.template.yml),
   including the installed Compose version's `!override` support. Verify a separate
   TLS proxy and exact forwarded-header trust before replacing wildcard HTTP
   publication with loopback. Preserve existing database and application volumes.
5. Set exact OAuth issuer/resource, registered Herd client and redirect. The server
   currently seeds clients only when absent: changing configuration does not prove
   an existing client's redirect/permissions have changed. Inspect the registered
   record through an authorized administrative procedure. Never edit its DB to
   bypass consent or create an authenticated human token.
6. Enable only the reviewed read path: OAuth required, HouseholdReadOnly true and
   **HouseholdWrites false**. The requested scope is `mcp.agenda.read` with
   `offline_access` for explicitly consented refresh; never `mcp.read`/`mcp.write`.
7. Complete adult consent and select the intended children. Record the exact
   integration name `shepherd`, grant ID, household, selected members and expiry
   through the authenticated adult's `/oauth/authorizations` view. Do not copy a
   human session/password into Herd or claim selected-child consent from a label.

## Private supervised enrollment

After independent review of the corrective PR, use `run/domusmind_enroll.py` with the private activation plan,
connection template and a copy of the actual effective runtime configuration.
The template needs exact public issuer/resource/client/callback values, not family
identifiers. The plan must contain actual verified transport/key/client gates,
approval references, `expectedHouseholdTimeZone`, and explicit private source CIDRs.
The household-zone gate remains unproven until returned by the authenticated source.

```bash
python3 run/domusmind_enroll.py --directory /PRIVATE/enrollment --runtime-config /PRIVATE/current-runtime.json --certificate /PRIVATE/callback.crt --key /PRIVATE/callback.key
```

This opens only the exact private callback address for at most five minutes.
Open its `/start` page through normally verified private HTTPS. The adult signs
into DomusMind directly, checks the household, and selects children. No password,
token, callback URL/code, child IDs or exported grant JSON is sent through chat.
The source's `/oauth/herd-grant` endpoint supplies only that bearer grant's metadata
and actual official zone; broad read tokens and revoked grants are rejected.

The callback consumes a valid state/code once, without request or exception-body
logging. A completed enrollment writes private `grant.json`, bound `tokens.json`,
`runtime-candidate.json` and a receipt. It never replaces the live configuration.
A failed/partial attempt is retained and cannot silently retry; revoke any issued
grant at DomusMind `/oauth/grants` before preparing a new attempt. Preserve the
original runtime and unrelated grants. The earlier `domusmind_access.py` manual
path remains available for compatibility but is not the supervised default.

## Supervised activation and acceptance

Pass `./run/check.sh`, hosted CI and independent review first. While the existing
Herd runtime is idle, back up private configuration and image/revision, qualify the
matching image in temporary isolated containers, then supervise the candidate
activation. Keep the existing inference service and other animals unchanged.
Neither the enrollment helper nor this document performs that activation.

Bound the real qualification to one Shepherd question and one post-revocation
question, at most six model requests total and the existing per-run budgets. Use
an already authorized selected-child grant and no broader account. Store any
operator-visible answer only in private mode-0600 evidence, outside logs and Git.
Check the authenticated gateway's scoped capability outcomes independently of the
model's prose. Confirm explicit household-local date/zone, permitted member set,
correct filtering and distinct empty/denied/unavailable outcomes.

Have the adult revoke the exact grant through the authenticated, CSRF-protected
DomusMind consent flow, then repeat a fresh scoped read. The next request must
return no family payload; an old idempotency key must not replay prior evidence.
The grant remains revoked until a new explicit consent. Fixtures cover write denial;
HouseholdWrites remains off during real qualification. Do not publish real family
names, events, household/member/grant IDs, tokens, callback codes or raw responses
in an issue, PR, telemetry or conversation.

Record implementation revision, complete local gate, CI, independent review,
container qualification, deployment revision, activation prerequisites, adult
consent, bounded real read and actual revocation as separate evidence. Leave
DomusMind issue #387 open while any real acceptance step is blocked. Rolling back
Herd does not undo a consent already granted: revoke it separately and preserve
private rotation state until intentional disposal.
