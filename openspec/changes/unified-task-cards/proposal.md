<!-- pdac-scope: cited -->

<!-- pdac:cite id="FR-REQUEST-TRACKING" digest="sha256:ce4e2b4ef3fcd19447dfe2f23192e7729313673640146a125f8e72a9d6a6ef89" -->
<!-- pdac:cite id="UC-CONSULT-AGENT" digest="sha256:b61a315d8a7ad582ae248357a06053ac2b3f2673afcf304aa07bf3387e08f538" -->

## Why

Individual queries disappear with a browser session and cannot be inspected beside
collaborative investigations. A consistent request card should make the public
result, actual activity and evidence easy to recover and read.

## What Changes

Retain bounded individual public queries at the authenticated gateway, expose a
shared operator history, and render the same card in both existing consoles.
Keep the conclusion short while allowing safe Markdown detail for records.

## Capabilities

### New Capabilities

- `request-tracking`: durable public individual history and common result cards.

### Modified Capabilities

None. Existing grants and independent inference budgets are preserved.

## Impact

Contracts, gateway product state and readonly history routes, AgentHost query
lifecycle, both browser consoles and their synthetic process/browser fixtures.
