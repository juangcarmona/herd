---
id: FR-CONDITIONAL-MAINTENANCE
type: functional-requirement
title: Event-driven bounded host maintenance
status: active
derived-from:
- UC-CONDITIONAL-MAINTENANCE
- BR-CONDITIONAL-CLEANUP
- CON-NO-REAL-MUTATION
verification:
- scenario: A healthy tick makes zero model, cleanup and notification calls; repeated unchanged pressure does not repeat assessment or success notices.
- scenario: Fresh pressure and an expired allowed generated fixture complete detection, bounded Suri assessment, deterministic cleanup, post-check and a recorded notification outcome.
- scenario: Symlinks, live processes, ownership changes, unapproved roots, exhausted limits and ambiguous interruption cannot produce a false successful cleanup or blind replay.
---

## Requirement

The product MUST separate one-minute local monitoring, incident-driven bounded Suri assessment and independently authorized conditional Castor cleanup. It MUST move the separate network collector to thirty-minute cadence while preserving the daily summary. Actual removals, remaining pressure, failures, recovery and Telegram delivery status MUST be retained without granting agents shell access, policy writes or credentials.

## Rationale

Timely detection should not imply continuous inference or unconditional housekeeping. The operator needs verified, conditional interventions with clear remaining limitations.
