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

No MCP OAuth, issuer/resource, Herd client/redirect or signing/encryption certificate
environment settings were configured. The only observed persistent application
mount was Data Protection state; that is not evidence of persistent OAuth signing
or encryption certificates. No new credentials were issued or copied. The separate
DomusMind MCP Product Change remains draft and its OAuth ADR remains proposed.
Its issue-387 contract says the accepted family model does not yet define the
household timezone source. These are concrete blockers before activation.

1. Obtain the relevant owner product decisions; do not silently apply either
   product's draft. Record the authoritative household timezone source and its
   actual selected value. A server default or operator guess does not satisfy it.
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

## Private preparation and enrollment

Use a new private directory; preparation refuses to replace existing operator files:

```bash
python3 run/domusmind_access.py prepare --directory "$HOME/.config/herd/domusmind"
```

This produces inactive connection and gate templates, without tokens or runtime
writes. Replace reserved `.invalid` URI placeholders and null identifiers privately
only after the corresponding decisions and verifications. Keep the directory 0700
and its files 0600. The private plan is a supervision checklist, not proof by itself;
retain actual transport, certificate, client and owner-decision evidence separately.

Create a private candidate runtime based on the actual active configuration. Add
`domusMindAgenda.shepherd` using the reviewed connection, and add exactly these two
grants to the existing kernel-authenticated Shepherd principal:

```json
[
  {"capability":"domusmind.children.resolve","node":"node-home","resource":"children-agenda"},
  {"capability":"domusmind.agenda.read","node":"node-home","resource":"children-agenda"}
]
```

Preserve other agents, grants and volumes. Update Shepherd's candidate manifest
requests separately; a manifest never grants access. Do not mount the connection,
token file or parent directory into AgentHost containers. Validate the candidate
with the matching gateway before any service change. Candidate credentials are
created only after private enrollment; missing token files fail closed at read time.

After all independent preparation gates are backed by actual evidence:

```bash
python3 run/domusmind_access.py preflight --directory "$HOME/.config/herd/domusmind" --runtime-config /PRIVATE/candidate.json
python3 run/domusmind_access.py begin --directory "$HOME/.config/herd/domusmind" --runtime-config /PRIVATE/candidate.json
```

Open the URL from private `authorization-request.json` on an authorized device.
Authenticate directly to DomusMind and explicitly consent as an adult. Select only
the reviewed children and name the integration `shepherd`. A private registered
HTTPS callback receiver must save its full callback URL in a mode-0600 file as
`{"callbackUrl":"..."}`. Do not use a public request-inspection service, shell
arguments, terminal logs or this conversation for callback codes or tokens. The
helper does not install a callback server; its verified private receiver remains
an operational prerequisite. Export the matching single authorization record from
the adult's authenticated listing to a second private JSON file.

```bash
python3 run/domusmind_access.py finish --directory "$HOME/.config/herd/domusmind" --runtime-config /PRIVATE/candidate.json --callback-file /PRIVATE/callback.json --grant-file /PRIVATE/grant.json
```

The helper validates state, expiry, exact redirect, issuer, actor/policy binding,
selected-child receipt and scope before privately storing issued credentials. A
consumed callback cannot be replayed. Keep raw enrollment evidence private and
remove the one-time callback file after successful supervision. The gateway
refreshes only these delegated credentials and atomically persists rotation.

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
