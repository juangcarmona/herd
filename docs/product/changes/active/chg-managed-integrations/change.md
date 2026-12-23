---
id: CHG-MANAGED-INTEGRATIONS
type: product-change
title: Manage scoped integration connections and capabilities
status: draft
base-revision: 2d2868d383b692dfa4b99de2aa45ffb48a0047a8
operations:
  add:
  - UC-MANAGE-INTEGRATION-CONNECTION
  - FR-MANAGED-INTEGRATION-CONNECTIONS
  modify: []
  remove: []
---

## Problem

Useful integrations are configured through feature-specific files and tools. An
operator cannot consistently tell which operations are installed, authorized
and verified, or which agents can use them.

## Intended Product Outcome

An operator can configure and inspect a connection for an approved integration
contract, select its reviewed capabilities and verify a bounded operation.
Installing, configuring, enabling and granting access remain separate decisions.
The same model covers inbound channels, outbound actions and knowledge reads.

## Rationale

Herd should offer repeatable controls across integrations while preserving
independent authority and the provenance of returned information.

## Affected Product Areas

Operator settings, connection lifecycle, role bindings, capability policy and
bounded execution.

## Open Questions

Which contract and provider should be used for the first verification after
the already reviewed household agenda reads? Which scopes allow an integration
to return document passages to each consuming application?

## Product Acceptance

A configured endpoint with no approved capability or valid grant is ineligible.
Revocation and contract drift are visible and prevent further execution. A
verified read shows the source and its outcome without exposing credentials.

## Out of Scope

Generic HTTP execution, automatic exposure of discovered tools, arbitrary
program execution, installation of unapproved packages or implied permission
to mutate household or infrastructure records.


## Tracking

<https://github.com/juangcarmona/herd/issues/82>
