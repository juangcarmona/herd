# Suricata: initial alert policy

Draft thresholds for observation, adjustable per deployment. Measurements and thresholds must be included with every alert. Do not infer an absent runner from a list of running containers: compare against an explicitly configured expected inventory and distinguish collection errors from unhealthy services.

- Disk: warn at 80% used and critical at 90%, considering filesystem space available to the service user. Report the affected filesystem and available bytes.
- Inodes: warn at 75% used and critical at 90%; check `/tmp` independently. Report available inodes and the filesystem.
- Runners: alert when a configured expected runner is stopped, missing, or unhealthy. State whether this is host service state, Docker state, or separately verified GitHub registration; these are distinct signals. Repeated restarts require a time window and persisted history, not a single snapshot.
- Data collection: alert if an expected probe fails or its latest snapshot is stale. Missing data is unknown, not healthy.

Disk and inode thresholds are implemented in the collector. Unavailable probes and unmounted configured filesystems are also recorded; the daily report and local journal contain these alerts. Deduplication, recovery notices, stale-data detection, runner inventory and external notifications remain future work. Suri observes and alerts. Castor actions require a separately defined policy.

## Lighthouse factory scope

Monitor the operational health of the Lighthouse and Control Center factory across its configured repositories, not a static list of currently running containers. Derive the inventory from the factory's configured sources, preserving repository identity and source freshness; do not assume a stopped or absent service is expected without an authoritative inventory. Observe runner registration and availability, queued or stalled workflows, failed or blocked stages, stale activity and Control Center connectivity where authorized sources expose them. Report unknown when discovery or permissions prevent verification. Distinguish GitHub job delivery from successful agent execution and final delivery. Suricata observes; existing Lighthouse lifecycle authority and Control Center evidence remain authoritative. This scope is proposed, not yet implemented.
