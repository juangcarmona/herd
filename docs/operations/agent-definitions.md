# Operator agent definitions

Open <http://192.168.0.3:17640/> on the trusted home LAN/VPN, or follow
**Añadir animal** / **Editar definición** from an agent console. All reachable
LAN users are trusted operators. There is no per-user login; do not publish this
port to the Internet or proxy it for untrusted clients.

Use the header's **Texto** selector to enlarge the interface and definition
editors. The [text preference](agent-console.md#text-size) follows navigation
between the operator console and agent pages on the same host.

Select an animal, edit `agent.json` / `instructions.md`, and inspect the server's
syntax, semantic and required-field diagnostics. JSON/Markdown syntax colors,
line numbers, undo/redo, file tabs and formatting use a locally bundled CodeMirror
editor. Required fields include every budget; effective defaults from legacy
manifests are included in the editor. Mission adequacy is still an operator
judgment; validation is deterministic, not an LLM review.

**Guardar borrador** persists a valid definition without changing running agents.
**Activar en Aspire** publishes the saved revision and schedules a restart of the
existing Herd Aspire service. It refuses to interrupt an active assessment. The
page polls for the loaded revision after restart; loading the definition does not
assert container readiness. Use the conversation or Aspire health check for that.
Editing recovery preserves unsaved input on failed saves; concurrent revisions
return a conflict. Unsaved navigation prompts before discarding local input.

A new animal has an immutable lowercase English name/ID (up to 32 ASCII letters,
numbers and hyphens), its own container, numeric UID, port and state volume. There
are sixteen additional slots, UIDs 62100–62115 and ports 17645–17660. Reserve those
UIDs for Herd; do not assign host accounts or unrelated containers to them. New
agents receive **zero grants**; requesting a capability does not enable its tool.
Their initial tools return a policy denial until the independent operator policy
has exact capability/node/resource grants. Existing agents retain existing grants.
This editor cannot write grants or secrets. A schedule value does not install a
timer. No real repairs or remote agent deployments are introduced.

## Enable and recover

The AppHost reads these operator-owned environment settings:

- `HERD_AGENT_CATALOG`: absolute private catalog path; unset disables management.
- `HERD_ALLOW_APPLY=1`: explicitly enables the fixed local Aspire-service restart.
- `ASPIRE_LAN_HOST`: the existing explicit private binding address.

The AppHost passes these settings and `HERD_OPERATOR_HOST` to the host gateway,
never to an agent. The Unix API cannot reach operator routes; the TCP operator
listener cannot reach agent/inference routes. Cross-site API requests, unexpected
Host values and writes without the exact Origin are refused. Browser styling
allows CodeMirror's generated styles; scripts remain self-hosted.

Bastion uses `~/.local/state/herd-runtime/control/agents-catalog.json` (0600,
inside the private gateway state directory). Source `agents/*` stays unchanged.
Drafts and active definitions publish atomically in that catalog, with revision
checks. A failed scheduling command restores the preceding active entries while
preserving drafts. If the restart does not execute, the drain lease expires after
two minutes. Never clear inference quarantine as part of definition editing.

Before updating Herd, back up the private control directory and systemd drop-in.
To roll back definitions, stop the user Aspire service, restore its previous
catalog, and start it again. Retain the matching image/package for source rollback.
The initial four agent volumes retain their existing paths. New named volumes
copy preallocated private UID-owned slots from the image; no root initialization
or Docker socket is exposed inside an agent.

## Verification

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run build:operator
./run/check.sh
python3 run/verify_management.py
./run/build_containers.sh
HERD_VERIFY_UI=1 python3 run/verify_containers.py
```

Browser checks use an owned fixture with activation disabled, inspect light/dark
desktop/mobile/reflow, and exercise create, JSON lint, persistence, keyboard file
tabs and stale-save recovery. Container qualification includes a catalog-defined
fifth animal, zero grants and a real isolated MAF flow against fake inference.
No test command above invokes the production restart endpoint or GPU model.

Live activation qualification is separate and explicitly restarts Herd. The
following command saves only trailing JSON whitespace in Hawk's definition,
asserts unchanged manifest semantics/instructions, then activates it through the
browser. Do not run during unrelated operation without restart authorization:

```sh
HERD_VERIFY_OPERATOR_LIVE=1 HERD_OPERATOR_URL=http://192.168.0.3:17640 \
  node run/verify_operator_activation.mjs
```
