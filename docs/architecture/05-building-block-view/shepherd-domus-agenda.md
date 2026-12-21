# Shepherd: delegated DomusMind agenda reads

<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->

Status: implementation candidate, not an activated integration. The bounded owner
request is recorded in draft `CHG-SHEPHERD-DOMUS-AGENDA`; it has not been applied.
DomusMind's separate draft Product Change and household timezone decision are not
accepted by this document. The [runbook](../../operations/shepherd-domusmind.md)
records the actual activation blockers and supervision steps.

## Source contract and responsibilities

The contract was inspected at DomusMind PR #225 merge
`1b28677068c9a6b9b9dd4889e3c3172734002122`, deployed as v0.3.0-beta.3, and issue #387.
Its MCP server and the pinned Herd client use official .NET MCP SDK 2.2.0 and
protocol 2026-07-28. The SDK handles discovery, JSON/SSE and transport framing;
Herd does not implement a competing wire protocol. Server instructions are not
added to the model's instructions, and the connector has no sampling, elicitation,
generic HTTP, resources or write tool interface.

The existing gateway authenticates the principal using kernel UDS peer credentials,
checks its manifest and exact independent grant, then supplies that principal to
`DomusMindAgendaAdapter`. The model cannot select a principal, OAuth client,
household, credential, member set or remote tool. The current slice binds only
Shepherd; connection configuration never creates a grant.

| Herd capability | Exact resource | Model arguments | Fixed remote call |
| --- | --- | --- | --- |
| `domusmind.children.resolve` | `children-agenda` | Logical node | `household_members_list` |
| `domusmind.agenda.read` | `children-agenda` | Logical node; `next-tuesday` or explicit date | `household_members_list`, then `agenda_get` |

An operator-owned connection binds the authenticated principal, logical node,
issuer/resource, client, household and selected member IDs. The private delegated
credential record repeats that binding, integration name and grant expiry. Source
member sets must match the configured selected children exactly; an adult or an
unexpected broad household result is rejected. DomusMind independently enforces
current adult access, child membership, scope and grant/token revocation.

## Credentials and transport

Only the host gateway accesses a regular mode-0600 token file in a private
non-symlink parent outside any Git tree. The file stays outside agent volumes, tool schemas, model
context, telemetry and Git. Fixed HTTPS endpoints use normal platform certificate
validation, no redirects and no proxies. A private exclusive lock serializes
refresh rotation; each call reloads current credentials. Rotated refresh and access
tokens are atomically persisted privately. A rejected refresh cannot fall back to
a human account. Transport HTTP methods are POST and protocol-session DELETE,
never household mutation tools. Replies and projected evidence are bounded.

Read data is returned only to the requesting authorized run. Persistent receipts
retain outcome metadata with no family payload. Repeating an old idempotency key
returns `fresh-domusmind-authorization-required` without cached content. A new read
always reaches current DomusMind authorization. This prevents a stored successful
result bypassing a later grant revocation. No agent-specific semantic memory or
household replica is introduced.

## Dates, projection and failure semantics

Herd requires a configured household IANA zone with the
`domusmind:household-settings` authority. Each read checks the zone and
authority returned by `household_members_list`. Missing or changed authority
blocks the request.

`next-tuesday` is the first Tuesday strictly after household-local today. On Tuesday
it means seven days later, and Shepherd asks when another meaning is intended.
For the selected-child `mcp.agenda.read` scope, Herd sends the same requested
household-local civil date in both `from` and `to` on `agenda_get`. DomusMind
looks up adjacent UTC dates internally and applies the household-local window.
Herd filters returned timed events against the same local-day bounds before
projecting them. All-day events retain calendar-date labels with an exclusive
end date. The projection includes only selected-child names, event title,
local offset-aware times, all-day state and status. Broader list, note and
family fields are rejected, and unknown source fields are excluded.
[DomusMind selected-child date handling at a3a7b300](https://github.com/juangcarmona/domusmind/blob/a3a7b3004c65b05cb65a1ec3fe7f17ec418e86a7/src/backend/DomusMind.Mcp/Tools/DomusMindReadOnlyTools.cs)

A complete successful response with no permitted events has status `empty`.
Authentication failure, wrong scope, revoked/expired consent, malformed or oversized
responses, missing timezone authority and unavailable transport remain failures.
They cannot become an empty agenda. Source failure messages and credential-bearing
exceptions are not returned to the model or operational logs.

## Evolution and review gates

[Private PKCE enrollment](../../../run/domusmind_access.py) uses a reviewed candidate
configuration, HTTPS discovery, exact issuer/resource, S256, one-use state, a
registered HTTPS redirect and an adult-exported grant receipt. It never logs
callback codes/tokens, borrows a human password or activates a service. Product,
transport, persistent OAuth certificate, client, network and adult-channel checks
are explicit preparation gates. No issuer, selected child or timezone is invented.

Independent review is required before merge. The owner prohibited subagents, so no
independent review is claimed from the implementation session. Local fixture checks,
hosted CI, reviewer acceptance, deployment, activation, real query and real
revocation qualification have separate evidence and gates.
