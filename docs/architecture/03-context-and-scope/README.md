---
title: System scope and context
arc42-section: "03"
description: The system boundary, its users, and its external interfaces.
---

# Context and scope

The [household agent ecosystem proposal](household-agent-ecosystem-proposal.md) records the owner's broader direction, proposed C4 views and journey delivery order. It is not the accepted deployed scope described below.

```mermaid
flowchart TB
  O[Operator: owns manifests and independent grants]
  O --> H[Herd: agents, gateway, policy, observations, state]
  H -->|OpenAI-compatible API only| AI[Local AI Bastion: existing NInfer and GPU]
  H -->|Deterministic approved reads| HOME[HOME LAN: Bastion and Node Home]
  HOME ---|VPN: actual terminator is Node Home| HUB[External EdgeHub]
  HUB ---|VPN| ALMO[ALMOROX LAN: Node Almorox]
  HOME --> HA[Existing Home Assistant and Zigbee2MQTT]
```

Bastion belongs inside HOME LAN. Node Home and Node Almorox are verified VPN
terminators from route/interface evidence. EdgeHub management access and complete
peer handshake health remain unverified. HA/Zigbee on Almorox is a desired/declared
integration rather than a verified deployment. Router registry history can be stale.

External applications may share NInfer; Herd cannot claim exclusive GPU control.
Home Assistant remains the home automation authority. Existing HA automations do
not require Herd, inference or a live control-plane connection.
