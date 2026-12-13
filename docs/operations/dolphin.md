# Dolphin: AI micro newsletter

Dolphin prepares up to three AI developments per edition in Spanish: a source-linked
title and one or two explanatory sentences per item. Its focus is agents,
multiagent systems, AI-assisted SDLC, software factories and local models.
The owner selected @dolphinnewsletter and the existing @herd_carmona_bot, then
requested implementation on 2026-12-13. This first slice saves drafts and requires
explicit edition publication. No unattended publication schedule is activated.

## Sources and editorial limits

The fixed feeds cover arXiv cs.MA, cs.SE and cs.AI; GitHub releases for Microsoft
Agent Framework, LangGraph and OpenAI Agents Python; and the Hugging Face blog.
This is a finite research cohort, not universal web browsing. Research considers
recent items from seven days and sends at most twelve deterministic relevance-ranked
candidates to Dolphin. A paper, release announcement or article retains its kind;
a paper alone does not establish reproduced results. Fewer supported items produce
a shorter edition without fabricated filler.

The title-only Hugging Face feed is supplemented with at most three bounded
reads of original blog pages. Missing article bodies are not summarized from
titles alone. Patch releases from a single SDK cannot fill multiple edition slots.

The trusted collector owns public network reads and a bounded private snapshot.
The model may select only known candidate IDs and bounded Spanish titles/summaries;
source URLs come from deterministic evidence. Source content is untrusted data.
Partial source availability is recorded and disclosed; failed research and invalid
model output remain distinct from a successful empty result.

## Runtime writing guidance

Dolphin declares `skills.required: ["write-like-human"]` with an empty optional
selection. Its `instructions.md` owns its mission and Spanish newsletter editorial
brief. The trusted shared catalog preserves the original writing skill at version
0.1.2 and source commit `a759761f1ce17328a7b46e1836cfe2cec3510365`.
The gateway delivers the selected bundle to native MAF `AgentSkillsProvider` in
memory. The required body and bundled text references are included before every
model request, including model continuations after tool results.

See [per-agent runtime skills](agent-skills.md) for catalog generation, bindings,
finite native resource reads and failure recovery. The static composer and separate
`mission.md` are replaced by native bindings; no generated embedded instruction
document needs regeneration. The mission's 16 KiB instruction limit and Dolphin's
64,000-byte request input budget remain; required content also has a separate bound.
Capability and publication grants retain their existing independent controls.

Actual model-input verification, real-model editorial quality and human acceptance
remain separate. The first published edition predates any runtime writing guide;
the later [static-writing verification](../engineering/dolphin-writing-verification.md)
is historical evidence of the preceding mechanism, not native-loading qualification.

## Private configuration and identity

The optional specialist uses dedicated UID 62101 and port 17646. Check both for
collisions before local activation. Its sole new grant is
`ai.news.read / bastion / ai-news`. Configure the gateway's `aiNewsFile` as the
absolute path to `~/.local/state/herd-runtime/dolphin/snapshot.json`. The agent
cannot access the token, change policy, browse directly or publish messages.
Runtime promotion, a real-model assessment and source-level verification are
separate evidence; definition presence is not deployment.

Channel configuration lives at `~/.config/herd/dolphin/channel.json`. It retains
numeric channel ID, username and bot ID, and a `tokenConfig` reference to the
existing `~/.config/herd/telegram/config.json`; it does not duplicate the token.
Never paste tokens into chat, commit private files or expose them to the agent.
Cricket's private-group pairing and existing sender remain unchanged.

Bind only the configured channel after the bot has been made its administrator:

```bash
python3 run/dolphin.py bind-channel
```

This reads Telegram identity, channel and membership metadata; it sends no message.
Both binding and publication check @herd_carmona_bot, @dolphinnewsletter, the exact
stored numeric identities and the bot's current channel posting permission.

## Supervised research, preview and publication

After the complete repository gate and independent review, provision the exact
optional runtime identity and snapshot read only within separately authorized local
activation. Keep the existing inference endpoint, peer grants and Cricket state.
The following research command performs bounded public reads and, when candidates
exist, a real Dolphin assessment through the existing shared inference gateway:

```bash
python3 run/dolphin.py research
python3 run/dolphin.py status
```

Use the returned twenty-character hexadecimal edition ID to inspect a saved draft:

```bash
python3 run/dolphin.py preview --edition EDITION_ID
```

Once that edition is selected for publication, this command sends a real message
to the channel and records Telegram's result:

```bash
python3 run/dolphin.py publish --edition EDITION_ID
```

A draft older than 48 hours cannot be published; research again. Do not equate
Telegram API acceptance with phone delivery or editorial acceptance. The intended
later cadence is every two days; publication hour and editorial review of examples
remain pending. A dormant research timer template, if present, does not authorize
installation, enablement or automatic publication.

## Retention and failure recovery

Private state under `~/.local/state/herd-runtime/dolphin/` contains the evidence
snapshot, research receipt and SQLite editions/delivery history. Saved draft
candidates are reserved until their draft expires after 48 hours; expired draft
candidates become eligible for fresh research. Uncertain/sending reservations
remain held for operator reconciliation, and published source IDs are suppressed in later research.
Retain this state across restarts to preserve deduplication.

Publication commits a `sending` state before network I/O. Successful confirmation
records `published`, message ID and delivered source IDs. Ambiguous failures record
`uncertain`; interrupted `sending` states also block automatic resend. Inspect the
channel and private receipt before reconciling such outcomes. No exactly-once
Telegram guarantee or automatic retry of uncertain editions is claimed.

Stop supervised research and publication to pause Dolphin. No recurring worker is
required for the first slice. To roll back a separately authorized local activation,
restore the backed-up Herd runtime configuration/image while idle, preserving peer
state and the inference service. Removing private Dolphin history resets its record
of drafts and sent sources and can allow repeated recommendations.

[Revision-bound verification](../engineering/dolphin-verification.md) records the
first supervised local activation and accepted Telegram API delivery separately
from pending editorial acceptance and unattended scheduling.

[Runtime writing verification](../engineering/dolphin-writing-verification.md)
records the correction which delivers the actual writing skill, the loaded
instruction comparison and the separate private editorial preview.
