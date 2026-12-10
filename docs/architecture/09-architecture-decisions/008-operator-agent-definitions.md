# ADR 008: Operator-owned definitions and dynamic Aspire agents

- Status: accepted for local trusted-LAN deployment
- Date: 2026-12-10

## Context

The owner needs to add animals and edit agent definitions with syntax colors,
semantic diagnostics and completeness checks. Agent processes must not gain
administrative access or modify their independent policy to implement that UI.
Aspire constructs its resource model at startup, and running agents cache their
manifest. Applying a definition therefore requires a supervised Herd restart.

## Decision

The trusted host gateway optionally serves an operator console on an explicitly
configured private IP, port 17640. This retains the existing trusted-LAN client
assumption: every reachable LAN user is an operator; per-user authentication is
not claimed. Host validation, strict same-origin writes, no cross-site API requests
and no CORS protect against browser-origin confusion. This endpoint must not be
published outside the trusted LAN/VPN.

The Unix listener rejects every operator route even for an authenticated agent.
The TCP operator listener rejects inference, capability and identity endpoints.
Containers have no TCP egress or catalog mount. The console accepts a declarative
manifest and Markdown instructions, never grants, credentials or shell commands.
CodeMirror is bundled locally with pinned packages and license notices.

An operator-owned JSON catalog keeps drafts and active definitions outside Git.
Strict parsing rejects duplicate/unknown fields; mandatory fields, configured
profiles, known capabilities, scopes, budgets and instruction limits are checked
again on save/activation. Effective legacy defaults appear explicitly in the
editor. Content revisions reject stale writes. Identity is immutable after save.
An atomic file replacement publishes desired state; existing manifests remain
unchanged. Existing exact grants are retained. Up to sixteen new agents receive
reserved UIDs 62100–62115, unique LAN ports and no grants.

Activation blocks new assessments and refuses active runs or inference work.
It invokes one fixed command to schedule a restart of the existing user Aspire
service. No request parameter can select a command or service. A two-minute drain
lease prevents a failed restart from indefinitely blocking the old process.
Aspire reconstructs its container resources from the same catalog as the gateway.
Each new animal receives its own named volume and the existing isolation limits.
A preallocated UID-owned state slot allows non-root startup with a read-only root.
The editor distinguishes saved drafts, loaded definitions and container readiness;
the latter is verified in Aspire or the agent health endpoint.

## Consequences

Activation currently restarts all Herd containers after queries finish; it does
not implement hot resource creation. Inference and remote observers are not
restarted. Schedules remain declarative and do not install new timers. Policy
editing, agent deletion and history/rollback UI are separate features. Private
catalog backups provide operator recovery. Local tests and deployment evidence
are recorded in the operator-console runbook rather than inferred from this ADR.
