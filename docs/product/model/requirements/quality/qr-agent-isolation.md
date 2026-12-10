---
id: QR-AGENT-ISOLATION
type: quality-requirement
title: Agent isolation
status: draft
quality-attribute: security
applies-to:
- UC-CONSULT-AGENT
verification:
- scenario: Attempt protected access from the isolated agent and verify deterministic
    denial.
provenance:
  source: docs/operations/aspire-container-verification.json
  confidence: high
  recovered-from: documentation
---

## Requirement

The product MUST deny an isolated agent direct IP, Docker socket and protected filesystem access while allowing its authenticated gateway flow.

## Measurement

The local non-destructive isolation suite must observe denial for every configured negative probe and success for the permitted fake-inference gateway round trip. This does not certify remote hosts.
