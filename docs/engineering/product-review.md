# Product review and recorded decisions

The complete initial proposal is [CHG-INITIAL](../product/changes/completed/chg-initial/change.md), with forty typed proposed artifacts and source provenance. The owner approved CHG-INITIAL and authorized local apply on 2026-12-10; ProductShape has materialized its forty artifacts. Merge acceptance and runtime qualification remain separate. See [the decision record](product-decisions.md).

## Decision 1: recovered baseline — approved and applied locally

Review the proposed baseline as the starting product contract:

- Independent specialized agents with kernel-authenticated identities, exact independent grants and finite execution/inference budgets.
- Read-only scoped observations with provenance and explicit unknown or cached state.
- Existing trusted-LAN specialist consoles and private validated definition editing; definitions cannot grant privileges.
- Principal-scoped execution metadata; current browser conversation content is session-local.
- Preserved compatibility application, synthetic actuation only, no claimed per-user login, distributed mTLS, remote command execution or real repair.

The proposal includes eight actors, six candidate language boundaries, six terms, six rules, four use cases, two journeys, three constraints, three functional requirements, one isolation quality requirement and one structured denial example. These describe recovered candidate intent. Historical deployment receipts are provenance, not a new operational certification.

The explicit owner decision covers this proposal and local apply. A later human merge accepts the baseline. It does not approve the entire broader evolution draft.

## Decision 2: first collaboration operator identity — trusted-LAN prototype authorized

The owner selected the existing trusted-LAN boundary for the first read-only prototype. Per-user OIDC follows later; the prototype must not claim per-user confidentiality.

Future OIDC adoption must use an actual shared provider, application client and tested permissions. No issuer, credential or account is invented here.

## Decision 3: communication authority

The proposed first pair is Hawk requesting connectivity evidence from Spider. Approve the exact permitted intent, target nodes/resources, membership visibility and cancellation principal through independent operator policy. An agent definition cannot issue those grants. Existing infrastructure grants are not widened by this proposal.

## Decision 4: shared request cards and history — approved and applied locally

On 2026-12-14 the owner approved the interactive task-card proposal and requested
implementation. [CHG-TASK-CARDS](../product/changes/completed/chg-task-cards/change.md)
was overlay-validated and applied through the installed ProductShape CLI. The
scope includes public individual query history shared with trusted-LAN operators,
consistent cards and bounded supporting detail. It excludes semantic model memory,
scheduled CLI history, new grants and household connector activation. Human merge
acceptance, source verification and local deployment remain separate facts.

## Decision 5: response length — approved and applied locally

On 2026-12-14 the owner requested concise guidance without token cutoffs for the local GPU agents. [CHG-SOFT-RESPONSE-LENGTH](../product/changes/completed/chg-soft-response-length/change.md) records that decision and its local apply. Token ceilings become optional and the six source agents leave them unset. Exact permissions, deadlines and model/tool-call limits are preserved. Merge, local promotion and real-model acceptance require their own evidence.

## Remaining scope boundaries

The pinned [manage-product skill](../../.agents/skills/manage-product/SKILL.md) states: “Human product approval precedes explicitly authorized apply; apply materializes a branch result, and human merge accepts the resulting baseline.” This is also the installed ProductShape initial-change route. That approval and local apply have now been recorded. The [first-slice readiness](first-collaboration-readiness.md) document prepares the journey and tests, and the foundation OpenSpec citations now resolve to the applied canonical artifacts. Commits, branch pushes, draft PRs and review agents are authorized by the standing clarification in product-decisions.md. Broad future-product approval, live grant expansion, owner merge and deployment retain their separate gates.

## Named animal individuals — owner-approved bounded increment

On 2026-12-16 the owner approved the explained species/profile/individual/execution
model and requested implementation with “Me gusta. Dale.”
[CHG-AGENT-INDIVIDUALS](../product/changes/completed/chg-agent-individuals/change.md)
records that scope and authorized local apply. Herd #47 tracks implementation.
SQLite migration, display names, personality and archival of undeployed individuals
retain independent grants and separate activation. Deployed retirement, live
promotion, provider accounts and broader society features remain outside this delta.

## Conditional Bastion maintenance — owner-approved bounded increment

On 2026-12-17 the owner requested the explained local-monitor, event-driven Suri,
conditional Castor and verified Telegram flow with “Dale. Si lo implementas ahora,
visto los inodos, debería recorrer el ciclo entero”.
[CHG-CONDITIONAL-MAINTENANCE](../product/changes/completed/chg-conditional-maintenance/change.md)
was overlay-validated, previewed and applied through the installed ProductShape CLI.
The explicit exception to the previous no-real-mutation constraint covers only
independently authorized expired generated temporary files. Castor has fixed typed
operations and exact independent grants; models cannot select cleanup paths or
change policy. The owner also authorized supervised local activation and one
real bounded incident/notification cycle under that policy. Source approval and
local apply do not prove review, merge, activation, real cleanup or message delivery;
those require revision-bound evidence. Broader repairs, Docker/worktree cleanup,
provider changes and inference reconfiguration remain excluded.

## Node Home observations — owner-approved bounded increment

On 2026-12-17 the owner approved the explained Node Home first slice with
“apruebo este alcance” and explicitly authorized “incorporarlo al modelo del
producto para continuar con la implementación”.
[CHG-NODE-RUNTIME-OBSERVATIONS](../product/changes/completed/chg-node-runtime-observations/change.md)
was overlay-validated, previewed and applied through the installed ProductShape
CLI. The approved scope is read-only host and selected runtime observations,
machine certificates, and independent central plus node-local permissions.
Home Assistant retains its private connector boundary. The owner excluded
project-quality integration from this delivery.

[ADR 013](../architecture/09-architecture-decisions/013-readonly-node-gateway.md)
bounds the isolated source experiment. Human merge, real Node Home installation,
operational enrollment/renewal, the real inventory producer, live grants and
continuous operation remain separate gates. This approval creates no mutation or
general remote-command authority.
