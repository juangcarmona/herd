# Minimal node observer runtime evaluation

**Status: historical prototype evidence.** On 2026-12-17, the owner selected
Rust as the experimental implementation candidate for the proposed node
observer. The owner subsequently approved and applied the first remote-read Product
Change in the working branch; ADR 013 bounds the source experiment. These
historical measurements do not qualify that transport or authorize deployment. The measurements below retain their original
scope: two minimal prototypes against a Sonar-shaped device-level loopback
fixture. That fixture is a measuring device only, not the product target, and
the comparison does not evaluate a SonarQube API adapter or project-quality
integration. It does not change or qualify the existing .NET EdgeRuntime.

## Method

Two dependency-free prototypes read `/proc/loadavg` and the first four `/proc/meminfo` lines, then issue the same raw HTTP/1.1 GET to a private fixture at `127.0.0.1:18765/api/system/status`. Both require the same fixed `UP` response body and use two-second connection/read deadlines. The Python harness owns only that fixed loopback fixture and measurement; neither observer accepts a command or URL. This tests deterministic local sampling and a small loopback exchange, not a production HTTP client, TLS/mTLS, reconnect, spool, authentication, or full edge transport.

Each mode had five fresh-process runs on this shared Linux x64 host. Startup is process launch to the explicit `ready` marker; first sample latency is separate. Collection RSS is the median resident set sampled every 200 ms during a four-second 10 Hz loop. CPU is process CPU ticks divided by the observed start-to-end window and one core; the window is measured per run rather than assumed to be exactly four seconds. The kernel tick interval is 100 Hz here. These short samples are approximate and host load can affect them. No idle-only mode was measured.

| Mode | Payload/distribution | Startup median | First sample median | Collection RSS median | CPU median | Rate |
|---|---:|---:|---:|---:|---:|---:|
| Rust 1.91.1, optimized native | 388,040 B executable | 1.8 ms | 1.2 ms | 2.20 MiB | 0.25% | 10.00/s |
| .NET 10 framework-dependent | 21,682 B publish directory | 49.2 ms | 30.6 ms | 37.88 MiB | 19.75% | 10.00/s |
| .NET 10 self-contained | 82,701,087 B publish directory | 45.8 ms | 26.3 ms | 38.73 MiB | 17.75% | 10.00/s |

The framework-dependent directory includes its PDB. It requires the .NET 10 shared runtime: that runtime was already installed on this host (75,634,774 B for `Microsoft.NETCore.App` 10.0.16), so incremental runtime download was zero here. On a host without it, runtime provisioning is an additional deployment cost. Rust's executable dynamically uses glibc and libgcc; it has no OpenSSL dependency. The self-contained .NET size includes its runtime. These are host-specific sizes.

The minimum Rust prototype had lower measured memory and payload size in this
specific short loopback fixture. The owner selected Rust for a focused
experiment; that selection does not derive from these numbers alone. The CPU
samples are especially noisy and the observed .NET values should not drive a
decision. Neither prototype includes the proposed observer's authenticated
transport, durable bounded offline retention, TLS, or operational controls.
NativeAOT was not measured. These results do not establish end-to-end
equivalence or justify replacing the current .NET runtime.

## Reproduction and evidence

From the repository root, reproduce the build and five-run measurement with:

```sh
artifacts_line="$(./run/benchmarks/node-observer/build.sh | tail -n 1)"
artifacts="${artifacts_line#ARTIFACT_ROOT=}"
python3 run/benchmarks/node-observer/measure.py --artifact-root "$artifacts"
```

The build creates a private `mktemp` directory, downloads pinned Rust 1.91.1 `rustc` and `rust-std` archives, and verifies their SHA-256 values before extraction. Hashes are from the [official dated channel manifest](https://static.rust-lang.org/dist/2025-11-10/channel-rust-1.91.1.toml) (manifest SHA-256 `483bb8b271168ee654e3be4f111beefa23b9d0c8b7f4a563a8278978dbe982e5`). No global install or profile change is made. The script also builds framework-dependent and self-contained .NET 10 outputs.

Measured toolchain: rustc 1.91.1 (`ed61e7d7e`), .NET SDK 10.0.116, shared runtime 10.0.16. Source SHA-256: Rust `94065aca864dbd1b818c9539e87b7c52cacec10336d732d183bf480004912057`; .NET `cde52b16b24d56d53b6a171a45a569fd8f6a1f287293b90aa8fb460bf87b0dac`. Measured Rust executable SHA-256: `f22577102abfe55dee010fe411a060a1b688fe61cb8dd61b0e931eff657b5546`; framework-dependent assembly SHA-256: `bbe0dfd4b5c2a201794c36d89dbf0ff71caf5841e71b4b705c951c8c2e560183`. Binary hashes identify the measured builds; rebuilt .NET outputs may vary with SDK/runtime patch versions.
