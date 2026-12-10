---
title: Introduction and goals
arc42-section: "01"
description: System purpose, stakeholders, and architecture goals.
---

# Introduction and goals

Herd observes two household networks joined through an external VPN hub, reasons
using an existing local inference API, and proposes bounded infrastructure work.
Initial production authority is read-only. Deterministic infrastructure behavior
must continue if inference, Bastion or VPN connectivity disappears.

Quality priorities: verifiable identities, default-deny authorization, no direct
administrative access from agents, bounded GPU demand, evidence provenance,
independently stoppable agents, and coexistence with the working application.
The operator owns grants and deployment; agents cannot change their authority.

The initial implementation uses .NET 10 / Microsoft Agent Framework 1.28.0 and
retains the working legacy baseline. [Discovery](../../discovery/current-state.md)
and [status](../../operations/status.md) are the evidence entry points.
