# Migration from the working Herd PoC

The original Local AI Bastion worktree and running services remain untouched.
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

Do not start a second LAN DevUI during this migration. The original remains at
192.168.0.3:17632. The extracted compatibility app can be qualified privately on
an operator-selected loopback port using external configuration if needed; it
retains the original broad trusted-operator account model and is not a hardened
production deployment artifact.

Cutover requires installed distinct identities, qualified systemd isolation,
approved observation/configuration provisioning, real tool/model qualification,
and explicit operator approval. Then enable one new agent at a time; stop its
individual timer/service to roll back. Never remove the original before acceptance.
This task does not change existing timers, network topology, SSH grants or inference.
