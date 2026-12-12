<!-- pdac-scope: cited -->

## Why

Shepherd cannot identify a room sensor when its available tools omit names, areas and entity IDs. The owner approved and explicitly authorized local apply and implementation of CHG-SHEPHERD-HOME-ASSISTANT-READS on 2026-12-12. Its nine artifacts have been materialized with ProductShape.

<!-- pdac:cite id="UC-QUERY-HOME-SENSOR" digest="sha256:ec48fda5e37995a037a3414da89a27ae9ca2290089dd2dce33937f07dcde2913" -->

## What Changes

- Add two focused Home Assistant reads with strict typed arguments, independent node/entity scope and broker-only credentials.
- Resolve entity/device area assignments and read one permitted entity state, preserving ambiguity, source failure and timestamp meaning.
- Expose tools by authenticated manifest requests and guide Shepherd through discovery followed by state retrieval.
- Qualify with synthetic Home Assistant HTTP/WebSocket and real gateway/MAF processes. Live activation remains separate.

## Capabilities

### New Capabilities

- `shepherd-home-assistant-reads`: scoped room lookup and identified sensor state.

### Modified Capabilities

None. Existing cached reads and other specialists remain compatible.

## Impact

Contracts, Core configuration/authorization/adapter, AgentHost tools, Shepherd instructions, Aspire credential forwarding, synthetic integration tests and operator documentation. No new package, persistent duplicate catalogue, MCP server or device action.
