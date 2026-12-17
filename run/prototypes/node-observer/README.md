# Local Rust node observer experiment

Rust is the owner's selected language for the next lightweight observer experiment.
This one-shot Linux executable samples its own host and can read the local
SonarQube process status. It is not connected to Herd's gateway or agents, and
cannot authenticate or authorize a remote request. It does not replace
`src/Herd.EdgeRuntime` or implement the proposed distributed protocol.

## Run and verify

Use Rust/Cargo 1.91.1. On a machine with rustup, select it without changing the
default toolchain:

```sh
rustup toolchain install 1.91.1 --profile minimal --no-self-update
RUSTUP_TOOLCHAIN=1.91.1 ./run/check.sh
```

The full repository check includes locked Rust tests and a release build.
For focused iteration, run `./run/check_node_observer.sh` with that toolchain.
Tests use synthetic proc data and private ephemeral loopback HTTP fixtures; they
do not contact the real SonarQube instance or install a service.

From the repository root, an operator can explicitly sample the current machine:

```sh
run/prototypes/node-observer/target/release/herd-node-observer --once
```

Adding `--sonarqube` explicitly enables one fixed GET to
`http://127.0.0.1:9000/api/system/status`. Run this only on a host where the operator
intends to read that local service. There is no endpoint, command, path or remote
node argument. The executable never selects another machine or assumes that
Bastion's services exist on NodeHome or Almorox.

## Output and bounds

The single JSON result uses `experimental-local-1`, not Herd's wire schema. It
contains a sample time, typed local load averages and total/available memory in
KiB. A load average is not CPU utilization. Missing or invalid host evidence
produces a fixed error and nonzero exit; it is never replaced with healthy values.

The optional SonarQube result projects only known process status and a bounded
version string. Upstream IDs and extra properties are not emitted. Failed,
malformed, oversized or unrecognized responses report `unknown` with a stable
reason; they never report `UP`. A service status of `UP` says nothing about code
quality, project analysis, PostgreSQL health or a SonarQube quality gate.

Proc reads are bounded to 64 KiB. SonarQube reads use a maintained HTTP client,
a two-second total deadline, an 8 KiB response-header limit and a 16 KiB body
limit. Redirects and environment proxies are disabled. HTTP is limited to the
fixed loopback service; distributed TLS/mTLS is not implemented. Arguments are
validated before sampling, and unknown or repeated flags fail. No shell, model,
background loop, mutation, credential handling, spool or retry is provided.

## Next boundary

The [contract proposal](../../../docs/architecture/05-building-block-view/node-observer-contract-proposal.md)
retains the open product and architecture decisions. Before an agent can use a
remote observer, qualify the versioned schema, authenticated node enrollment,
central and independent local grants, deadlines, certificate renewal/revocation,
freshness and bounded replay/retention. The first transport rehearsal belongs in
an isolated TLS fixture. Fleet installation and real grant changes require their
own explicit authorization. This experiment provides no evidence for those paths.
