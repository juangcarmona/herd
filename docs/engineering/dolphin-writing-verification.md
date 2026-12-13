# Dolphin runtime writing guidance correction

Historical receipt: the static composition mechanism below is superseded by
[native per-agent skill bindings](../architecture/05-building-block-view/agent-skills.md).
Its checks qualify the recorded earlier revision, not the native implementation.

Evidence recorded on 2026-12-13 for implementation
`e07a5fbf2dd19f84c7d12ef7eb5c89abde72bb01`. The initial published edition described
in [the first delivery receipt](dolphin-verification.md) did not include the writing
skill in Dolphin's model context. The development assistant's reading of a method
was not evidence of its delivery to the runtime agent.

## Implementation and checks

The composer embeds the pinned `write-like-human` 0.1.2 instruction body and its
applicable voice reference, from `juangcarmona/skills` v0.2.1, commit
`a759761f1ce17328a7b46e1836cfe2cec3510365`. Original resource hashes are checked
against the existing unmodified operational catalog lock. The source mission and
newsletter brief remain editable separately from generated instructions.
No retired toolkit source, additional runtime tools or skill filesystem mount
is involved. Optional worked examples are not embedded for this slice.

The complete `./run/check.sh` gate passed at the final implementation: 156
compatibility checks, 99 platform assertions, 72 collaboration assertions, 56
collector tests and 98 other Python tests; product validation retained 16 existing
warnings and no errors. Three focused instruction tests cover generated freshness,
tampered source rejection and the existing 16 KiB instruction limit. The isolated
fake-provider integration asserts that the full writing body and voice reference
reach the model's actual system instructions. This catches the original omission,
where only the mission text was sent.

Independent review in the separate detached checkout used the pinned `review-pr`
method through `e07a5fb`. No outstanding findings remained. The review explicitly
required checking loaded runtime state rather than treating source tests as live
activation evidence. The source snapshot, capability grants, publication selection
and credential boundaries were preserved. Dolphin's input-request budget increased
to 64,000 bytes for the skill and evidence; the instruction document limit remains
16 KiB and no other animal's budget changed.

## Runtime refresh and private preview

Before refresh, the active definition still contained 1,454 instruction bytes and
an input budget of 48,000 bytes. After the supervised idle refresh, all six agents
were ready, the active Dolphin definition matched the generated source byte for
byte, and its input budget was 64,000 bytes. The final instruction document contains
11,463 UTF-8 bytes with SHA-256
`9fb01307ae26486bfae02ecb71935f99c7627850f196d037a76bbf3f9ed9e1bb`.
The Dolphin container was started after the refresh; no native image or inference
service change was needed because the gateway supplies the instructions at startup.

An initial private preview confirmed delivery but still contained translated prose
such as "en candidate" and dense changelog lists. The final mission brief asks for
one main contribution, idiomatic Spanish, preserved technical meaning and conditions,
and fewer secondary release details. A final private preview used the same three
published source IDs, the original source excerpts and the prior published draft.
It completed two real model requests, 9,827 actual tokens and one authorized
snapshot read. Source IDs, deterministic links, item count and text bounds passed
the existing validator. The A2A title now uses "versión candidata".

The preview and original evidence remain in private operator storage. The original
snapshot was restored after the comparison. No second edition was inserted into
the publishing outbox and no Telegram message was sent or edited during this
correction. The originally published edition and delivery deduplication remain.
Supplying the guide is verified; writing quality and acceptance still require
editorial judgment. Unattended publication remains disabled.
