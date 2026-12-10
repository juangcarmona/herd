---
title: Architecture constraints
arc42-section: "02"
description: Technical, organizational, and convention constraints that shape the architecture.
---

# Constraints

- One monorepository and one .NET solution; no cross-repository project references.
- Local AI Bastion owns models, GPU lifecycle and shared AI infrastructure.
- Herd owns its agents, capability policy, state and its own admission limit.
- Existing model endpoint/service and deployed Herd must remain operational.
- New services bind Unix sockets only; no public listeners are introduced.
- No real repairs, remote runtime installations or privileged service activation.
- English implementation/docs; operator-facing assessments may be Spanish.
- No Kubernetes, mandatory broker, graph database or new identity platform.
- Architecture follows project-local ArcShape 0.4.0, canonical arc42 sections and
  decisions under section 09. The retired agent-toolkit is prohibited.

Actual host: Linux x86_64, Landlock ABI 8; user namespace mapping is unavailable.
Dedicated service-account installation requires an operator. OS restrictions are
not equivalent to application tool filtering.
