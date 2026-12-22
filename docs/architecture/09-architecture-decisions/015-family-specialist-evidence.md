# ADR 015 — DomusMind calls Shepherd for scoped evidence selection

Status: proposed for review. The overnight authorization covers implementation
and synthetic qualification. Promotion and live family acceptance remain pending.

## Context

DomusMind owns the family bot, cursor, shared Agenda and list reads, user
permissions and delivery. On 21 December the owner authorized implementation
of a narrow specialist path using that receiver. Routine questions and the
scheduled Agenda work independently of Herd.

## Proposed decision

Use an optional private mTLS listener on Herd ControlPlane. A dedicated
DomusMind certificate maps to an exact household, audience and operation in
Herd's protected live policy. Herd admits a caller-supplied projection for
bounded Shepherd inference using its existing broker and budgets. Service
executions have a separate principal namespace and expose no agent tools.
The model selects evidence indices. The gateway renders only the original
matched rows and returns the effective model and execution ID.

DomusMind obtains current human consent, binds the projection to the original
audience and rechecks authorization before sending. Herd verifies its service
grant again before returning content. Both applications keep family payloads
transient. This path remains independent of the separate private bot proposal
in [ADR 014](https://github.com/juangcarmona/herd/blob/22c82f0e67e3efdc9eb98b8d86ad4108ceecaedc/docs/architecture/09-architecture-decisions/014-telegram-entry.md).

## Consequences

The endpoint adds a certificate and policy to operate. Disabling it leaves
direct readings and scheduled delivery available in DomusMind. The dedicated
listener confines the service credential to one operation surface. Existing
UDS authentication, agent authorization and node enrollment still govern
their own paths. The endpoint can use the existing loopback model profile
with one bounded call and no cloud fallback.

[Contract, verification and deployment requirements](../06-runtime-view/family-specialist-evidence.md)
