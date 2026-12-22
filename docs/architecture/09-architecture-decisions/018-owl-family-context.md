# ADR 018 — Coordinate family topics with Owl

Status: proposed.

DomusMind keeps the sole Telegram receiver and owns current identities, permissions, native interaction, command effects and receipts. Herd runs the bounded Owl service worker and delegates to Rooster for Agenda or Squirrel for Shopping. The operator Pack remains independent.

The [Owl context runtime](../06-runtime-view/owl-family-context.md) adds an opt-in versioned transport to the existing native family listener. It uses the same machine admission and shared broker and workload budget. Each fixed worker has a separate role manifest and model execution. A child result links to its actual Owl parent execution. Neither worker can execute household actions or request operator tools.

Herd stores only scoped semantic context and acknowledgement state. DomusMind commits domain effects under its own authority before delivering a receipt. A receipt can bind a confirmed Shopping topic and update focus in turn order. Reset and close invalidate pending outcomes. An unavailable target stays unavailable for implicit actions until DomusMind establishes a valid selection. Topic state never establishes authority. A normal restart keeps current context. An older restore starts with fresh or reset actor context and uses live explicit list lookups to rebuild it.

Using one mutable “last list” would lose explicit topics and can mix actors. Reusing the operator Pack would add unrelated history and tools. Versioned native workers provide specialized interpretation and attribution with no additional service or model server. The [Product Change](../../product/changes/active/chg-family-intent-coordination/change.md) remains draft.
