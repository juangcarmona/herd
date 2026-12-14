# Bounded Hawk–Spider investigations

The candidate operator console can ask Hawk one connectivity question, show its
request to Spider, retain gateway-captured route evidence and display Hawk's
answer. Server history survives browser reload and control-plane restart. The
operator can cancel active work. This feature is disabled unless the private
runtime document explicitly enables collaboration; publishing this source does
not change the running deployment.

## Authority and limits

The existing trusted-LAN operator listener owns conversation creation, history
and cancellation. It provides shared operator access, without per-user accounts
or confidentiality. Agent routes remain available only through the Unix socket;
the kernel UID selects the principal. Public messages contain task summaries and
evidence, never private model reasoning.

The `collaboration` runtime field has `enabled`, `grants` and optional `limits`.
The supported communication grant is the exact tuple:

```json
{
  "sender": "hawk",
  "recipient": "spider",
  "intent": "connectivity.investigate",
  "capability": "network.routes.read",
  "node": "bastion",
  "resource": "routes"
}
```

Communication policy does not grant infrastructure access. Spider must also
request that capability and have its own independent exact runtime grant and
node scope. Changing an agent definition cannot grant authority. The current
slice admits one child at depth one. Defaults bound each investigation to 120
seconds, four model attempts, six tool attempts; token ceilings are optional and unset by default.
Retries consume the shared call allowance and any explicitly configured token reservation. Missing upstream usage remains unknown;
a reservation is not a measured token count.

Workers poll authenticated inboxes through the existing AgentHost. Hawk releases
its run before Spider claims work; no inference admission is held while waiting.
Each phase shares the existing agent work gate with standalone assessments.
Directory availability is advisory and does not guarantee admission.

## Persistence and recovery

The gateway stores the bounded public history in a private
`collaboration/investigations.db` below its state directory. Schema version one
uses SQLite transactions with full synchronous durability and a private directory
and file. There is no automatic browser-history import. Retention stops new
conversations at the configured capacity instead of deleting evidence silently.

An accepted, unclaimed phase can resume after restart. An interrupted claimed
phase becomes `uncertain` and is never automatically replayed. Outstanding model reservations also persist inference quarantine before recovery admits new work. Cancellation and
terminal state are committed before legacy run tokens are closed. Cancellation
of an admitted model request retains the existing inference quarantine: a local
HTTP cancellation cannot establish that upstream computation stopped.

Back up a stopped gateway's complete state directory or use SQLite's consistent
backup interface for the database; copying a live database file alone is not a
backup procedure. Preserve the prior application and state backup before an
owner-authorized promotion. An older gateway rejects the new runtime field under strict configuration parsing.
Rollback therefore also restores its compatible private runtime document. The
older application does not serve this history and must not retry uncertain investigations.

## Synthetic qualification

Run the complete repository gate first, then the owned fixture:

```bash
./run/check.sh
python3 run/verify_collaboration.py --browser
```

The fixture requires Docker, Linux container isolation and a Puppeteer-compatible
Chromium browser. Set `PUPPETEER_EXECUTABLE_PATH` when using a system browser. It
reserves loopback port 17640, publishes the candidate into a unique temporary
image and starts Hawk and Spider under distinct numeric UIDs. It uses synthetic
inference and an explicitly synthetic collector. Its containers, volumes and image
are removed afterward; the live image tag and runtime configuration are untouched.
Browser screenshots are regenerable local artifacts under
`.state/collaboration-previews`.

These checks establish this bounded synthetic journey and its failure cases.
Real-model behavior, deployment, live policy and operator acceptance require
their own authorized qualification.

## Availability before submission

The operator console checks `/operator/conversations/status` before enabling a new
investigation. Disabled collaboration and missing effective communication or
recipient read permission remain distinct from an empty history. Refresh checks
configuration again without discarding the question. The gateway also rejects a
new investigation before persistence when its exact communication/read policy is
missing; replay of an already accepted request retains its existing identity.

This workspace covers Hawk–Spider connectivity on `bastion/routes`. It does not
route household questions to Shepherd. Home Assistant sensor tools and a broader
collaboration flow require their own configuration and accepted scope.

For local activation, preserve the current private runtime document and a
consistent stopped-gateway state backup, then configure `collaboration.enabled`
and the exact communication tuple above. Also grant Spider the independent
`network.routes.read` tuple for `bastion/routes`; a grant for resource `network`
does not satisfy resource `routes`. Keep all other grants, agent definitions,
credentials and unrelated runtime settings intact. Restart only Herd through its
existing Aspire service and check status readiness, authenticated worker
heartbeats and the browser. Health alone does not qualify a real-model exchange.

## Model budget awareness

Standalone assessments and collaboration phases receive their configured agent
budgets and server-issued deadline in the model instructions. These values are
ceilings, not a live balance of shared investigation allowance. Enforcement stays
in the gateway. The instruction asks for required tool calls before explanation
and space for the result; it cannot guarantee model compliance or prevent a
truncated response. Shared investigation limits remain independent and may end a
phase earlier. No usage warning threshold or adaptive budget increase is implemented.

Spider's default output ceiling is 2,000 tokens. Its instructions distinguish the
exact delegated `bastion/routes` resource from legacy standalone `network` reads.
This changes neither infrastructure grants nor the investigation's existing
time, model-call and tool-call bounds. Local operator definitions can override
source defaults and must be inspected separately when qualifying a deployment.

## Question fit, short answers and incomplete output

Before delegating, Hawk returns a validated scope decision: delegate, unsupported,
or clarify. Unsupported and ambiguous questions terminate with a public limitation
and no child read. The decision is model judgment; the exact gateway capability
and communication policy remain the authority. This is not a general router and
cannot invoke Shepherd or establish that a household integration is available.

Synthesis returns an explicit answered/insufficient-evidence outcome and one to
three summary strings, each at most 240 characters. Insufficient evidence has its
own terminal state even after a successful route read. The UI shows the question
and answer or limitation first, with execution details and evidence in a native
disclosure. Existing history is not rewritten or retroactively judged answered.
An execution-complete label describes the workflow, not independent verification
of the operator's goal.

The gateway recognizes an explicit provider `finish_reason: length`, retains actual
usage, records output-limit telemetry and rejects the partial completion with 422.
It neither retries that output nor quarantines known-completed upstream work.
Workers report a public output-limit failure instead of accepting a truncated
answer. Missing finish metadata is not inferred from word count or punctuation.
Synthetic qualification covers unsupported/unclear questions without irrelevant
reads, insufficient evidence, oversized summaries and explicit provider truncation.
Real-model question fit and answer adequacy require separate operator acceptance.


## Shared request history and cards

The operator history also includes served individual queries, even when
collaboration is disabled. Selecting an individual record is a readonly operation
and does not route it through Hawk or Spider. Both consoles use the same card,
with the public response before activity/evidence and usage disclosures. The
collaborative conclusion remains short; optional supporting Markdown detail is a
separate bounded public message. Data remains literal text, including model HTML.
See [the request history contract](agent-console.md#request-cards) for private
storage, authenticated ownership, limits and recovery.

## Response length

The local GPU source definitions leave `maxOutputTokens` and `maxReservedTokensPerRun` unset (or null); `collaboration.limits.maxReservedTokens` is also optional. The gateway removes generation token fields when no explicit ceiling is configured. Existing positive settings remain enforceable, so private active/draft overrides must be inspected during promotion. Concision is requested in agent context. Long valid summaries and details remain accepted inside the 64 KiB public message envelope. Provider-reported truncation is still an incomplete response.

Input byte admission and any explicit output reservation remain recorded separately from measured usage. An uncapped output has no pre-dispatch token upper bound. Deadlines, model/tool counts, scope, cancellation and shared concurrency are unchanged.
