# Migration from the working Herd PoC

The original Local AI Bastion source worktree is retained unchanged. Its old Herd
DevUI is stopped; the active Aspire service now runs this repository’s four-container
application. The model service remains unchanged.
`docs/discovery/extraction.json` records the selected working-file hashes and
source base commit; it is a working-tree extraction, not a claim that the source
commit alone contains all migrated behavior. Credentials, private launch settings,
state, build artifacts and models were excluded.

The extracted baseline passed its existing 156 .NET assertions and 56 Python tests
before introducing architecture changes. The same source layout is retained:
`src/Suricata`, `src/AppHost`, `src/Herd.Tests`, `src/collector`. It compiles without
Local AI Bastion source. Collector-relative paths remain compatible with that tree.
Old product docs/example paths are historical compatibility material, not current
instructions to create or manage inference infrastructure.

| Compatibility role | Preserved behavior | New runtime direction |
|---|---|---|
| Suri | Health snapshots and diagnosis | Suricata manifest, gateway-mediated observations |
| Castor | Read-only review/proposals and `/inspect` workflow | Remains compatibility-only; no real automatic repairs |
| Hawk | Scoped discovery and maintained household map | Hawk manifest, safe map projection and explicitly granted discovery |
| Raven | Read-only network perspective | Remains compatibility-only; Spider adds route/VPN proposal role |

The owner authorized replacing the old application with the new four-container
runtime on 2026-12-10. Qualification covered distinct kernel-authenticated UIDs,
resource limits, egress/filesystem denial, shared admission, real tool/model calls
for each role, and rendered desktop/mobile light/dark interfaces. Aspire now owns
four container resources and one gateway, all healthy. The single `herd` project
resource and old `:17632/devui/` endpoint are no longer running.

The network observer timer now executes `src/collector/house_observer.py` here;
the daily assessment timer now executes `run/scheduled_assessment.py` through
Suricata's bounded gateway path. It produces one infrastructure assessment,
replacing the old three direct-model daily tasks. CI work preparation is not a
new agent capability. No inference service, topology, SSH grant, remote runtime
or real repair permission changed. See the [runbook](aspire-containers.md) for
private rollback backup locations and operational limits.
