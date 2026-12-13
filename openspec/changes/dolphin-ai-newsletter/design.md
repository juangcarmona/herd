<!-- pdac-scope: cited -->

<!-- pdac:cite id="UC-READ-AI-MICRO-NEWSLETTER" digest="sha256:421dd49ed2e6202935d397108922b7826e3a477dc60f4b18f72d2f6a52ac4bd4" -->
<!-- pdac:cite id="FR-DOLPHIN-AI-NEWSLETTER" digest="sha256:8213f17ea5b50ce744319b82f2ead34241a6af89ab4a390a64b8b7975a8cc5be" -->
<!-- pdac:cite id="BR-KERNEL-IDENTITY" digest="sha256:401c53202b45395785dd533a7d3a5a309b9b439efe8b5e5cba16abbd27fa86bc" -->
<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->
<!-- pdac:cite id="BR-BOUNDED-EXECUTION" digest="sha256:396fefadab6ad5d5b4e12c0746db5cfa60fc2043d270d5ab90beb49457684c5d" -->
<!-- pdac:cite id="BR-EVIDENCE-PROVENANCE" digest="sha256:6a6fbbebe59411ccde57935fa845b6fb2bfe96b642be8da9b50c312ec1774342" -->

## Context and architecture authority

The canonical design lives in
[the building-block view](../../../docs/architecture/05-building-block-view/dolphin-ai-newsletter.md).
The operator collector reads fixed RSS/Atom feeds and sanitizes a bounded recent
snapshot. The gateway independently authorizes Dolphin's exact snapshot read;
Dolphin selects only known IDs through existing bounded model admission. The
operator runner validates the selection and saves a durable draft with deterministic
source URLs. Explicit saved-edition publication uses a separate channel configuration
and the existing privately stored token. Agent/model content cannot select URLs,
filesystem paths, channel identity, credentials or grants.

## Tradeoffs and limits

Finite feeds and deterministic preselection provide predictable cost and a small
attack surface, but cannot prove the three most important developments globally.
No generic browser, queue service, additional credential copy or model-server change
is needed. Treat external content as data, and retain source/publication timestamps.
Telegram acknowledgement and local persistence cannot provide exactly-once delivery;
uncertain sends must not be blindly retried as new editions. Failed sources and
invalid output remain visible rather than becoming false empty success.
