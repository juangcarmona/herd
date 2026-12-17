# Local Rust node observer experiment

Rust is the owner's selected language for the next lightweight observer experiment.
This one-shot Linux executable samples its own host load averages and memory from
`/proc`, then emits one bounded JSON object. It is an isolated seed for a future
node gateway: it has no remote Herd transport, authentication or authorization,
and does not replace `src/Herd.EdgeRuntime` or implement the proposed distributed
protocol.

The proposed host/container/systemd scope and deployment boundary are described
in the [contract proposal](../../../docs/architecture/05-building-block-view/node-observer-contract-proposal.md).
Herd already has a trusted Home Assistant connector. DomusMind's own private
backend integration remains proposed. SonarQube project quality belongs to
Lighthouse Control Center; this executable does not query SonarQube.

## Run and verify

Use Rust/Cargo 1.91.1. On a machine with rustup, select it without changing the
default toolchain:

```sh
rustup toolchain install 1.91.1 --profile minimal --no-self-update
RUSTUP_TOOLCHAIN=1.91.1 ./run/check.sh
```

The full repository check includes locked Rust tests and a release build.
For focused iteration, run `./run/check_node_observer.sh` with that toolchain.
Tests use synthetic proc data and do not contact network services or install a
service.

From the repository root, an operator can sample the current machine:

```sh
run/prototypes/node-observer/target/release/herd-node-observer --once
```

## Output and bounds

The single JSON result uses `experimental-local-2`, not Herd's wire schema. This
revision removes the previous optional SonarQube output and CLI flag. It
contains a sample time, typed local load averages and total/available memory in
KiB. A load average is not CPU utilization. Missing or invalid host evidence
produces a fixed error and nonzero exit; it is never replaced with healthy values.

Proc reads are bounded to 64 KiB. Arguments are validated before sampling, and
unknown or repeated flags fail. No network access, shell, model, background loop,
mutation, credential handling, spool or retry is provided.

## Next boundary

The [contract proposal](../../../docs/architecture/05-building-block-view/node-observer-contract-proposal.md)
retains the open product and architecture decisions. Before an agent can use a
remote observer, qualify the versioned schema, authenticated node enrollment,
central and independent local grants, deadlines, certificate renewal/revocation,
freshness and bounded replay/retention. Fleet installation and real grant changes
require their own explicit authorization. This experiment provides no evidence
for those paths.
