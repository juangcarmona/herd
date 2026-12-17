# Conditional Bastion maintenance

This opt-in source increment separates cheap local detection, bounded Suri analysis
and deterministic Castor execution. Product approval and local apply are recorded
in [CHG-CONDITIONAL-MAINTENANCE](../product/changes/completed/chg-conditional-maintenance/change.md).
The owner requested supervised local activation and one real incident cycle on
2026-12-17. This runbook alone does not establish that activation, deletion or a
Telegram message occurred. Record the exact source revision and actual effects
in the deployment receipt.

## Schedule and cost boundary

The one-minute monitor reads local filesystem counters, available memory and load.
It does not traverse directories, probe remote machines, invoke inference or send
an ordinary healthy notice. Filesystem byte and inode pressure are separate
conditions. Memory and load readings provide context; they do not justify deletion
of unrelated files.

A new or worsening incident can trigger one bounded Suri assessment through the
existing authenticated API. Durable incident state suppresses unchanged successful
assessments. Failed assessment retry is subject to cooldown; it is not a request
on every tick. Recovery does not request another model assessment. The existing
daily Suri summary remains independently scheduled.

The existing network collector moves from five-minute to thirty-minute cadence.
It remains separate from the local monitor. A quiet local monitor tick does not
run that collector.

## Castor and authority

Castor is an independently isolated AgentHost individual. Its fixed deterministic
maintenance endpoint calls only `maintenance.temp.plan` and
`maintenance.temp.cleanup`, for node `bastion` and resource `temporary-files`.
The gateway authenticates the kernel principal and checks the manifest plus exact
independent grants. Definitions, portraits, observation text and model advice
cannot grant these operations. The endpoint accepts no caller-selected paths or
commands and does not consult the model to decide deletions.

The optional runtime `MaintenancePolicyFile` points to private operator policy.
A fixed helper in the trusted gateway context owns candidate discovery and
validation; the agent cannot read the policy, Telegram credentials or host
filesystem. Planning is bound to the admitted execution and expires. Cleanup
rechecks fresh pressure, candidate identity and limits rather than trusting an
old plan or a claim that a file is unused.

## Request maintenance from the conversation

Owl requires an independent pack consultation grant to `castor`. Castor remains a
separate identity from Shepherd; an absent grant must be reported as missing
connectivity, never as proof that no maintenance agent exists.

Ask Owl or Castor to clean Bastion. `ProposeBastionCleanup` prepares a fixed,
ten-minute confirmation card and ends that advisory turn. No deletion has started.
The operator uses **Confirm cleanup on Bastion** in the same conversation. This
trusted-operator HTTP action durably queues one fixed Castor turn. Cancellation or
expiry does not queue it; repeated confirmation returns the existing decision.
Read-only routines and specialist child answers cannot propose execution.

The Castor worker recognizes gateway-issued confirmed work and bypasses inference.
Its kernel-authenticated request invokes the same exact plan/cleanup capabilities,
empty arguments and private policy used by the native maintenance endpoint. The
gateway obtains the actual adapter results and records the receipt and attributed
answer; the worker/model cannot supply a successful maintenance answer. Confirmed
work shares the agent execution budget, lock and durable conversation state.
Restart or cancellation after a possible effect remains uncertain without replay.
The trusted gateway can attach the already admitted execution's actual receipt after
its ledger run closes or expires. Settlement checks the persisted Castor claim and
confirmed started operation; it never reopens execution or accepts model receipts.

The conversation offers no host shell, path selector, Docker pruning or remote
actuation. Approved `/tmp` caches may live on tmpfs; reclaiming their allocation
does not free the root disk. The result must preserve remaining pressure and
no-candidate/blocked outcomes. Manual conversation maintenance records its result
in the conversation; this route adds no Telegram send. The existing conditional
monitor and its Telegram policy remain separate.

## Initial policy and exclusions

Initial activation is limited to exact operator-owned generated dependency-cache
roots found by a read-only inventory under `/tmp`. Approved examples are NuGet
`packages` and generated `node_modules` fixture trees, with a minimum retention
of forty-eight hours and finite scan, entry, byte and time limits. These examples
are not wildcards or an instruction to scan every cache. Only exact roots in the
private operator allowlist are eligible. Do not copy private roots or candidate
lists into Git. Symlinked ancestors and symlink leaves are excluded in this slice.

Before approval, inspect ownership, age, filesystem identity, known process
references and container bind mounts. The trusted helper uses a fixed process-reference observer when ordinary
operator procfs visibility is insufficient. The private policy's `referenceImage`
must pin an immutable operator-selected image ID. The ephemeral observer has the
host PID namespace, no network, a read-only container root and no host bind mounts.
Its narrowly scoped visibility requires `SYS_PTRACE`, `DAC_OVERRIDE` and an
AppArmor exception; this is trusted host-side authority, never the isolated
Castor container. The fixed observer reads process metadata only, does not call
ptrace or execute supplied code, and returns use/completeness counters without
process paths, environment or command lines. Image, code and exact scope must be
verified before activation. Incomplete inspection blocks cleanup. This snapshot
cannot establish that another process will never begin using the files later.
Ambiguous or active candidates remain excluded. The deterministic
helper must revalidate targets and use descriptor-anchored traversal so a symlink
or directory replacement cannot redirect deletion.

No Docker image, volume or container pruning, worktree removal, repository source,
operator configuration, conversations, raw observations, model files or running
service data is approved. A broad cache location, free-space crisis or a model's
recommendation does not expand the allowlist. Retention and roots require a
separate operator policy decision when expanded.

## Verified outcomes and Telegram

Persist bounded progress before external effects, then retain actual removed
entries, reclaimed allocation, fresh byte/inode measurements and remaining
pressure. A bounded cleanup can finish successfully while the host remains under
pressure. Report both facts. A denied or incomplete cleanup cannot produce an
“I cleaned Bastion” success notice.

Use the existing privately paired Telegram group. Send verified intervention,
meaningful recovery or failure notices with deduplication. Retain delivery status;
Telegram API acceptance is not evidence that a human read the message. Do not
invent a new group, bot token or pairing during deployment. A missing pairing is
an explicit delivery prerequisite.

Interrupted possible cleanup or send effects remain uncertain. Reconcile retained
state before any follow-up; do not blindly repeat an uncertain operation or claim
exactly-once deletion/message delivery.

## Monitor invocation

After reviewing the immutable installed scripts and private configuration, the
operator runs one occurrence with:

```bash
python3 run/conditional_maintenance.py --config /absolute/private/config.json
```

This invocation can perform real cleanup and send a notification when the private
policy and activation flag permit it. It is not a dry run. The configuration binds
private state, existing Suri/Castor URLs, cleanup policy, the existing Telegram
pairing, `cleanupEnabled` and monitor thresholds. Credentials remain in the
existing private pairing file. Do not pass policy roots or tokens on command lines.

The user-systemd templates are `deployments/systemd/herd-maintenance.service` and
`herd-maintenance.timer`. They expect immutable scripts under
`~/.local/share/herd/conditional-maintenance/` and private configuration at
`~/.config/herd/conditional-maintenance/config.json`. The timer waits one minute
after each completed occurrence, so slow incidents do not overlap minute ticks.

## Supervised activation and recovery

Run deployment commands as `juan` on Bastion. Before restarting Herd, record the
reviewed source and immutable image identities, verify the complete repository
gate and back up the affected private runtime, maintenance state and user-systemd
configuration. Keep state backups private. Inventory the actual incident and
initial exact roots; source tests do not establish production eligibility.

Provision the isolated Castor allocation and only its two exact maintenance grants.
Keep the existing seven agents, retained volumes, household authority and inference
service unchanged. The one-minute monitor timer and thirty-minute collector cadence
must be verified from live user-systemd state after authorized activation; a
committed template is not installed scheduling evidence.

For the first real cycle, retain before/after pressure, the bounded Suri execution
identity, Castor execution and receipt identity, actual policy-bound effects and
Telegram delivery metadata. Verify agent health and inference service identity
following the Herd restart. A model assessment or Telegram failure must remain
visible and cannot be substituted with synthetic evidence.

To stop new effects, disable the monitor timer and revoke Castor's maintenance
grants. Restore prior timer configuration and the matching immutable release for
runtime rollback. Deletions are irreversible; recovery must not depend on deleted
files, which is why the allowlist is restricted to disposable generated output.
Preserve receipts and reconcile uncertain work before re-enabling monitoring.

See [ADR 012](../architecture/09-architecture-decisions/012-conditional-maintenance.md)
for the narrow exception to the previous synthetic-actuation boundary.
