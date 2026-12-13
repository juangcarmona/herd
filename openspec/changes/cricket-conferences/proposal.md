<!-- pdac-scope: cited -->

## Why

The owner selected Cricket and requested implementation of a daily conference scout
on 2026-12-12. The bounded product intent has been applied locally with ProductShape.

<!-- pdac:cite id="UC-FIND-CONFERENCE-CFPS" digest="sha256:f401fbe4c5e325becef2088b25da118223286ecb8791a9b090e83eb0c69d746f" -->

## What Changes

Add a scoped Cricket identity, bounded public CFP discovery and primary validation,
an editable private profile, retained opportunity decisions and daytime Telegram notices.

## Capabilities

### New Capabilities

- `cricket-conferences`: daily verified public CFP recommendations.

### Modified Capabilities

None. Household agents and their grants retain their current behavior.

## Impact

Gateway snapshot reads, optional specialist definition, operator runner, private
outbox, timer templates, source/assessment/notice tests and operator runbooks.
