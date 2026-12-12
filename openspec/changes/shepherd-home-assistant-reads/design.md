<!-- pdac-scope: cited -->

## Context and decisions

The approved identity rule requires authoritative area assignment and explicit time semantics.

<!-- pdac:cite id="BR-HOME-SENSOR-IDENTITY" digest="sha256:53d4d02434dcaf2ad202b86fe8d9685499189cf02485af92b9fbc5cc532e5346" -->

The ArcShape [building-block design](../../../docs/architecture/05-building-block-view/shepherd-home-assistant-reads.md) owns boundaries and interactions. Runtime configuration supplies fixed per-node endpoints, credential environment references and at most 64 explicitly permitted sensor entities. The gateway enforces strict capability arguments and entity scope before adapter dispatch. Only the gateway inherits the referenced credential in Aspire.

The adapter uses authenticated WebSocket registry reads and fixed REST state reads, bounded responses, no redirects/proxies and a ten-second source deadline within the execution deadline. Source data never supplies instructions or permissions. Lookup returns at most 20 matches, ambiguity and incomplete classification; state reads return explicit source/retrieval timestamps and no inferred physical sample timestamp.

AgentHost registers FindHomeSensors and ReadHomeEntityState only for requested capabilities. Other generic capabilities remain available; old duplicate home-map reads are suppressed when focused tools exist. The default live manifest/grants are preserved until explicit promotion. Standalone clarification asks for a self-contained follow-up because no conversation-memory feature is introduced.

## Verification and rollout

Use an owned fake source and fake inference with actual gateway/MAF to verify room resolution without an entity ID in the question. Verify entity overrides, ambiguity, unassigned sensors, denial before network access, malformed/oversized source responses, authentication, cancellation, redirects and preserved legacy checks. Actual credentials, private entity scope, source transport and live bounded acceptance are separate promotion prerequisites.
