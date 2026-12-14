<!-- pdac-scope: cited -->

<!-- pdac:cite id="FR-REQUEST-TRACKING" digest="sha256:ce4e2b4ef3fcd19447dfe2f23192e7729313673640146a125f8e72a9d6a6ef89" -->
<!-- pdac:cite id="UC-CONSULT-AGENT" digest="sha256:b61a315d8a7ad582ae248357a06053ac2b3f2673afcf304aa07bf3387e08f538" -->

<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->

## Responsibilities

TaskHistory owns atomic bounded public-query records in operator-tasks.json,
separately from metadata-only telemetry. Its caller principal comes from the
existing kernel identity. The operator listener reads a merged summary index;
full individual records are retrieved on selection. AgentHost records acceptance
before inference and persists the visible answer before reporting it to the caller.
Only operator queries explicitly opting into public history are retained; legacy HTTP and scheduled CLI runs remain unchanged.

The shared DOM renderer owns safe text formatting and disclosure state. Existing
agent-session entries remain readable as a legacy fallback; they are not imported
or represented as server history. Collaborative results retain short summaries
and may add bounded optional Markdown detail without new capabilities.

## Recovery and privacy

The operator workspace retains its trusted-LAN shared-access model and labels the
new public query history accordingly. Interrupted tasks become uncertain; reload
never replays model or tool work. Full or unavailable history prevents a new
individual query from reaching inference. The 1,000-record capacity never silently
evicts accepted requests. Existing telemetry, actor isolation and policy remain.

## Rollback

Preserve a stopped-gateway state backup and prior image before any separately
authorized local promotion. An older gateway ignores operator-tasks.json and does
not replay it. Restoring the previous source and compatible private configuration
restores its existing consoles; retain the new history file for later recovery.
No connector credential or model-server change is part of this deployment.
