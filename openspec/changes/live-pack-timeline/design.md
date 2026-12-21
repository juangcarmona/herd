<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-PACK-PROGRESS" digest="sha256:7ad106d3a92761fdd4b379504c807df46e6fb23b278b523cbbf65235e8dea80a" -->
<!-- pdac:cite id="UC-PACK-CONVERSATION" digest="sha256:d018a4b702be8faf91845101c7b9f99f390046c3bce6518c08b98ffca8096cc1" -->

## Decisions

The trusted gateway knows the kernel-authenticated principal and the active pack
execution. Only that association selects upstream streaming; caller-supplied
streaming remains rejected. The existing serial admission, retries before a
successful response, execution deadlines, usage accounting and quarantine stay
in force. The model slot remains occupied until the complete provider response.

OpenAI-compatible SSE deltas reconstruct one ordinary completion for MAF,
including indexed fragmented tool calls and optional final usage. Only content
text enters the operator progress store; provider reasoning and tool arguments
do not. Missing terminal choices or DONE, malformed frames and oversized input
are interrupted outcomes with quarantine for ambiguous upstream work.

Progress retains at most 128 cycles and 65,536 preview characters per cycle in
private state. Clipping is explicit; canonical completed answers remain separate.
Queued/running progress recovered after restart is interrupted, never replayed.
Browser SSE uses bounded subscriptions, 250 ms change checks and periodic heartbeats.
It is read-only and separate from the model request cancellation token. Reconnecting
receives current snapshots and stable cycle IDs, without resubmitting operations.

The compact timeline uses existing portraits and platform tokens. Cycle activity
is subdued and expandable; incremental response text remains normal contrast and
is inserted as text, while completed answers retain the established safe Markdown.
Native details state and keyboard focus survive updates. Reading above the latest
output does not force the viewport to the bottom. Reduced motion is respected.

## Verification

Owned real gateway/MAF tests gate the provider between partial and final output,
verify private reasoning exclusion and measured usage, disconnect the operator
feed without cancelling work, and exercise an abruptly terminated provider.
Focused parser tests cover framing, UTF-8 and fragmented tools. Browser journeys
must observe actual early text, source cycles, final handoff, responsive themes,
large text and user controls. Existing complete repository gates remain required.

## Operational boundary

Real-model smoke and local promotion are supervised, separately bounded actions.
No provider credential, raw prompt or household observation belongs in Git.
