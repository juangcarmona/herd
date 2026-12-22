# ADR 016 — Answer from admitted household document evidence

Status: proposed for review.
Date: 2026-12-22.

## Context

The owner wants to ask about school meals and a wedding invitation from Documents. The DomusMind candidate at `e7f70fb07949b4c3e4195138ce92a2f4245a445d` retrieves current passages and constructs citations. A synthetic mobile test found the expected passage first for four questions using local embeddings. A question about bank details absent from the invitation still returned passages. The candidate exposes retrieval and has no generated document answer or finding of insufficient evidence.

The specialist in Herd #71 admits a DomusMind service request through mutual TLS and returns a selection from authorized Agenda or list rows. Its response is restricted to rendering original row values. The connected synthetic Agenda receipt `5d859ce73c0b460b9ec0df4bf5992063` binds the actual DomusMind producer to `qwen4-ninfer` and Herd admission, with revocation before delivery verified. This is separate evidence from document retrieval and from the document answer proposed here. [Herd #71](https://github.com/juangcarmona/herd/pull/71) · [DomusMind candidate architecture](https://github.com/juangcarmona/domusmind/blob/e7f70fb07949b4c3e4195138ce92a2f4245a445d/docs/architecture/09-architecture-decisions/ADR-0017-own-documents-and-project-search.md)

## Decision proposed

Add a separately versioned document-answer operation to Herd's existing ControlPlane. Reuse its private service admission, bounded Shepherd execution, opt-in configuration and approved local inference path. Establish an independent purpose grant and evidence/result rules. Keep the existing `herd-family/1` request and wire behavior for Agenda and lists. The URL, serialization, audience binding mechanism and numerical limits remain joint design decisions with DomusMind.

DomusMind owns the original PDF, ACLs, source and file revisions, and the page map. It resolves the audience and consent, retrieves restricted evidence from Yaker, and assigns per-attempt passage references. Herd interprets only that admitted evidence. Its response identifies supported facts and missing information, with references to the input evidence. DomusMind validates the references, revalidates the full evidence set and destination, and constructs the visible citations and authorized links. The [runtime view](../06-runtime-view/document-evidence-answers.md) describes the trust boundaries and qualification plan.

The target personal web flow accepts questions about the authorized library from an authenticated Documents view. Start verification on a selected synthetic PDF. Explain the permitted sources and local processing in context. A voluntary question authorizes one bounded personal attempt within current ACLs and local processing policy. The application still checks each applicable boundary. This requires neither a provider chooser nor a second consent prompt per attempt. A future Telegram path has durable group consent for eligible shared revisions and the intended roster, with fresh checks at delivery. Existing scope and ACL checks continue to apply.

## Alternatives considered

| Option | Fit and tradeoff |
| --- | --- |
| Existing cited search | Continue to offer it independently. It preserves current guarantees and gives the reader evidence, but can rank irrelevant passages when the requested fact is absent. |
| Extend `herd-family/1` with a documents operation | Reuses the same endpoint at the cost of changing row-selection semantics, output verification and the pairing-centric audience assumptions of that contract. A new consent purpose would still be needed. |
| Separate document-answer operation in ControlPlane | Reuses admission and the local execution path while allowing independent evidence validation, result limits and revocation. Requires coordinated consumer and provider changes. This is the recommended option. |
| Let Herd retrieve passages or run a separate inference service | Moves household eligibility or an additional operational dependency into Herd. The first slice only needs the existing DomusMind retrieval authority and the existing Herd broker. |

## Consequences

The two DomusMind reads can coexist with the specialist off. A later release can revoke document admission or disable its route independently. Preserve current clients, poller, scheduled publication and the protected agenda path. Do not copy the synthetic listener's certificates or grants to production. Establish real local profile admission and content-free observability on the intended hosts under separate authorization. Changes to permissions, indexing, OCR and automatic actions require their own decisions. The [Product Change](../../product/changes/active/chg-document-evidence-answers/change.md) remains a draft.
