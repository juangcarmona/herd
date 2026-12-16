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

An individual has an immutable lowercase English ID (up to 32 ASCII letters,
numbers and hyphens), an editable display name, a species and an optional exact
starting profile version. Multiple individuals can share a species while keeping
independent personality, state and permissions. Species controls presentation;
profiles copy instructions, requested capabilities, skills and limits. Publishing
a new profile version does not change individuals. Selecting a species snapshots
its default personality; later edits do not silently update existing individuals.

The definition editor exposes these fields before its advanced JSON/Markdown
files. **Species and reusable profiles** maintains defaults and publishes a new
immutable profile version from the current editor. **Archive individual** and
**Restore individual** preserve undeployed IDs and definitions. Deployed or pending
agents require supervised retirement before archival; this console does not stop
them or erase retained history.

Saving creates only a draft. Separate activation allocates a container, numeric
UID, port and state volume. There are sixteen reserved slots, UIDs 62100–62115
and ports 17645–17660, with existing allocations preserved. New identities receive
**zero grants**; profiles and requested capabilities never issue permissions.
The editor cannot write grants or secrets. A schedule value does not install a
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

When `HERD_AGENT_CATALOG` names a `.json` file, the catalog uses an adjacent
`.db` SQLite database. A direct `.db` path is also supported. Existing valid JSON
is imported once after validation and retained unchanged as a recovery source.
SQLite then owns drafts, active allocations, species, profile versions and
archived IDs. Changing old JSON does not update the database. Corrupt or
unsupported databases fail closed rather than falling back to older state.
The private database is created with mode 0600; source `agents/*` stays unchanged.
Transactions persist catalog changes, generation checks reject stale processes,
and individual revisions reject stale editor saves. A failed activation scheduling
command restores the preceding active entries while preserving drafts.

Before separately authorized promotion, stop the runtime and back up the entire
private control directory, existing systemd drop-in and matching image/package.
A pre-migration JSON file lacks later SQLite edits. Rollback must restore the
matching whole control backup and old binary; deleting the DB is not a rollback
strategy. Never clear inference quarantine as part of definition editing.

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
