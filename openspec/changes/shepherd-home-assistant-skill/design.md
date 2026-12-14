<!-- pdac-scope: cited -->
<!-- pdac:cite id="UC-QUERY-HOME-SENSOR" digest="sha256:ec48fda5e37995a037a3414da89a27ae9ca2290089dd2dce33937f07dcde2913" -->
<!-- pdac:cite id="FR-AGENT-SKILL-BINDINGS" digest="sha256:cf53bbfabe90b4870f10ae128bdb7fd5294d3d3b8d828aa6a2abdacae43b59a6" -->

## Architecture

The canonical [agent skill view](../../../docs/architecture/05-building-block-view/agent-skills.md)
owns the runtime design. Herd.Core embeds one explicit first-party skill resource;
resolution rejects external catalog shadowing and retains existing bundle bounds.
Only the selected method reaches native MAF. No new import path or script runner
is introduced. Original operational lock bytes and exports remain unchanged.

## Qualification

Owned HTTP/WebSocket fixtures qualify tool use, area precedence, ambiguity and
missing credentials. The separate explicit evaluator uses the configured local
model sequentially against owned sources, with at most six runs and four model
requests per run. It records source scope and cannot contact a household or
perform a physical action. Baseline guidance comes from an explicit Git revision.
A private terminal helper can verify one allowed real sensor and stage a credential
outside Git; it cannot change services, policy or runtime configuration.
A private mobile handoff also supports HA's authorization-code flow: a one-use
state plus a browser cookie bind the callback. Its exact private origin is the
client identifier. The credential file binds the gateway to the node, HA root and
exact sensor set, and expires locally after 30 days. The gateway refreshes access
tokens at that fixed HA root without exposing either token to agents. An issued
grant remains recorded privately if a subsequent scoped read fails, so the
operator can revoke it. This adds no HA service-call capability. The installed HA
version does not enforce PKCE; transport follows the existing trusted private
HTTP or normally verified HTTPS contract, without claiming public-web suitability.

## Recovery

Restore the prior Shepherd definition together with its matching gateway package
if reverting to a version without the first-party skill. Preserve private state,
credentials and grants. No active runtime was changed during fixture evaluation.
For OAuth enrollment, revoke the named client session in HA before deleting its
dedicated private directory. Reverting a deployed OAuth connector to an older
gateway requires removing its connection or privately provisioning the older
environment-token format; do not silently substitute credentials.
