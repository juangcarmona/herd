# Containers — deferred

Production initially uses dedicated Linux users and systemd. No container is
required or launched by this repository. A future container profile must preserve
kernel-bound workload identity, read-only application/configuration, separate state,
no privileged mode, no Docker socket, and no direct agent network access. A UID
mapped through a container user namespace is not automatically an existing host
principal. Review that trust boundary before enabling container workloads.
