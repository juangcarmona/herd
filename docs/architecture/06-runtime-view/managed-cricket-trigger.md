# Managed Cricket trigger

The Pack routine form can preview and save a Cricket source-change check. Preview validates the schedule and returns the owner, timezone and prospective next occurrence. Creation saves the schedule paused. Resume starts future occurrences under the established Pack operator trust model. The same form and endpoints still serve ordinary read-only routines.

At each due civil slot, the gateway checks Cricket's fixed `conferences.opportunities.read / bastion / conferences` tuple against its configured identity, grant and read-only manifest. It reads the configured bounded snapshot only after authorization. A verified empty input or a previously processed eligible revision records `no-news` and `not-sent`. It creates no agent turn, model reservation or Pack message. A missing, stale, partial or malformed snapshot records `unavailable`. A changed revision queues one Cricket turn. The gateway compares the worker's actual read to the admitted revision before treating a result as verified. The managed trigger has no publisher.

The decision and its slot are committed with any queued turn under the Pack state lock. The receipt includes trigger and occurrence IDs, scheduled/manual origin, slot, policy ID and digest, operator control surface, schedule approval and time, reason, work outcome and delivery outcome. Actual agent executions link back to the same receipt. No raw conference content enters the receipt. Receipts retain at most 2,048 occurrences in Pack, pruning the oldest terminal ones. A pruned manual receipt never makes its old request key eligible again.

Existing Pack state stays on schema 1 until the first managed routine is saved. Creating one moves Pack to schema 2 so older gateways refuse the file instead of treating managed routines as ordinary schedules. Before enabling the first managed routine, retain a consistent schema 1 backup. For rollback after creation, stop the new gateway and preserve its schema 2 state and receipts. Restore the matching schema 1 backup and previous release together, then reconcile any effective work since that backup before resuming schedules.

Inspect the card under Pack → Routines → Trigger decision, or use the existing thread detail API. Manual runs use their own idempotency key and leave the scheduled slot unchanged. A due managed slot with overlapping work is recorded as skipped. The scheduler evaluates the current civil day and leaves earlier missed days behind. A normal restart with the same Pack state retains the last consumed slot. Claimed work interrupted by restart becomes uncertain without an automatic retry. An older restore requires operator reconciliation before admitting schedules, since a prior state image may lack the newest receipts.

This is a local candidate for one configured snapshot reader. The conference collector, existing timers and the notification channel retain their ownership.

## Local verification

From this checkout, build using the locked dependencies and run the owned gateway fixture:

```bash
python3 run/build_skill_catalog.py
dotnet build Herd.slnx
HERD_TRIGGER_PROOF=1 python3 -m unittest discover -s tests -p test_managed_trigger.py -v
dotnet run --project tests/Herd.Pack.Tests --no-build -- .
```

Set `HERD_TRIGGER_SCREENSHOT` to an external PNG path and optionally set `PUPPETEER_EXECUTABLE_PATH` to an installed Chromium binary to capture the real Pack card. The process fixture uses a temporary state directory, synthetic conference evidence and a counting fake model. It seeds a due slot while the fixture gateway is stopped, then lets the native startup scheduler consume it. It also kills and restarts the fixture after an agent claims changed work to verify restart recovery.
