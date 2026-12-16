# Agent console

The primary interface is now the [shared Herd workspace](pack-conversations.md).
Its Agents view opens definition and execution details without changing browser
origin; Activity reads previously retained independent queries and investigations.
The individual ports below remain diagnostic interfaces and link back to the shared
workspace. A query on an individual port remains an independent assessment.

Each isolated agent serves the same Herd console on its existing private-LAN
port. The sidebar selects an agent by navigating to that container; it does not
relay its requests through another agent. The selected agent is authenticated
at the gateway from kernel peer credentials. Other agents' liveness is not
inferred from their static navigation links.

The console provides a query workspace, durable public request history, execution history, requested capabilities, configured budgets, inference
measurements and policy/tool events. Markdown headings, lists, tables and code
are rendered with DOM text nodes. Model HTML is displayed as text, never executed.
Queries are independent assessments, not a persistent model conversation.

## Text size

The header's **Texto** selector offers 100%, 125%, 150% and 200%; 125% is the
larger default. Typography uses relative units so the preference and browser
text settings affect labels, conversations, telemetry and definition editors.
Browser zoom remains available.

A non-sensitive host cookie shares the preference between agent ports and the
operator console. Each origin also retains a local fallback. When browser storage
is blocked, selection still works on the current page. Existing pages refresh
the shared preference on focus. This preference grants no operational authority.

The owned collaboration browser fixture checks computed font sizes, reload,
cross-port navigation, keyboard selection, blocked storage and light/dark reflow
at 320, 390, 768 and 1500 pixels. It uses synthetic inference and a uniquely
tagged temporary image; it does not replace the live deployment image.

## Measurement definitions

- Input/output/total tokens come from the upstream model's `usage` fields. Missing
  or invalid counts are unknown, not zero. Multiple model calls can belong to one
  assessment; repeated prompt tokens count again as reported by the model.
- Effective throughput is output tokens divided by inference wall time, including
  prompt processing and bounded retries, excluding admission wait. Aggregate speed
  is the ratio of summed output tokens to summed measured times. It is not pure
  decode speed, TTFT or GPU-wide throughput.
- Median latency covers completed measured inference calls, excluding queue and
  tools. Queue wait is measured separately at the central admission broker.
- Tool decision duration includes waiting for the serialized capability gateway,
  authorization and the deterministic adapter. A denial is not a successful read.
- Run closure means the run was closed; it does not certify every operation
  succeeded. Older runs without completion timings display an unknown duration.

The display retains at most 120 inference samples and 100 runs per agent within
24 hours, plus up to 80 recent audit events. Global sample storage is bounded to
1,024 entries. Charts show up to 24 samples from that window. These are retained
windows, not lifetime totals. A restart preserves measurements and completion
timings; separate timing metadata keeps the prior ledger schema readable.

`GET /api/telemetry` relays the kernel-authenticated `/telemetry` response for its
own agent. The response excludes prompts, model output, arguments, credentials,
inference endpoints, event hashes and peer-agent histories. Shared admission
counts reveal only aggregate occupancy. Polling is every ten seconds and never
runs an observation tool, network scan or model request. Unavailable telemetry
retains the last snapshot with an explicit stale indication.

Served operator queries are retained as private product data at the gateway in
`operator-tasks.json`, separately from telemetry and audit. The 1,000-request
capacity is shared across agents. Each public question is bounded to 4,096
characters and each public response to 65,536 characters. Full or unavailable
storage prevents new query inference; accepted records are never silently evicted.
Only the authenticated execution owner can write a question or result. The browser
explicitly sends `retainPublicQuery: true` with a request identifier. Legacy HTTP,
CLI and scheduled assessments do not opt in and are not added to this public history.

The specialist sees its own records through `/api/tasks`; the trusted-LAN operator
workspace combines them with collaborative investigations through a summary index.
Full responses load on selection. Queries and responses are shared with operators
of that workspace; there is no per-user confidentiality. They never enter telemetry,
audit or automatic model context. Interrupted queries become uncertain after restart
or closure without a retained result, and history access never replays work.
Browser session storage retains up to twenty legacy/cached query pairs per origin;
these are not silently imported into server history. Theme preference persists in local storage. The existing LAN trust
model remains: pages do not implement per-user authentication or public hosting.

## Qualification

Run `./run/check.sh`, then `./run/build_containers.sh` and
`HERD_VERIFY_UI=1 python3 run/verify_containers.py`. The latter uses four real
containers, fake inference and Puppeteer; it verifies measurement usage fields,
peer separation, queue concurrency, container restrictions, Markdown injection
safety, failed-draft preservation, keyboard tabs, browser query restoration,
run inspection, and rendered desktop/mobile light/dark layouts. Screenshots are
private artifacts in `.state/console-previews`; fake-provider data is not evidence
of live inference performance. Real-model acceptance is separate and bounded.

Design reference: [Microsoft DevUI tracing and observability](https://learn.microsoft.com/en-us/agent-framework/devui/tracing).
This console uses Herd's metadata and policy boundary; Aspire remains the link
for broader application resources and logs. Full Aspire trace retrieval has not
been qualified by this console change.

## Request cards

Individual queries and investigations use the same presentation: public question,
recorded activity, response, then native disclosures for activity/evidence and usage.
A returned individual response is labeled **Response ready**, rather than verified
task success. Collaborative partial results keep their insufficient-evidence state.
Missing measurements remain unknown. Evidence timestamps and freshness are shown
only when supplied by retained structured evidence; task completion cannot create them.

The safe Markdown subset supports tables, lists and code through text nodes. The
concise collaborative summary remains bounded; optional supporting detail is
bounded to 2,400 UTF-8 bytes at the worker and the existing per-message gateway
limit. An explicit three-sentence request omits additional supporting detail.
New activity polling reads stored state only, with bounded frequency and no tool
or model calls. Request history remains available when collaboration is disabled.

The shared card uses Lighthouse semantic roles mapped to Herd's existing product
palette. Overall agent metrics are available in a native disclosure, keeping the
request and result ahead of operational charts. Selecting a retained operator
request folds the new-investigation composer without discarding its draft.

Presentation guidance applies only to operator queries that explicitly opt into public history. Declared
machine-readable output contracts take precedence; scheduled CLI consumers retain
their existing model instructions and JSON output requirements.
