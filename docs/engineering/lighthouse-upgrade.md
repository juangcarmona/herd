# Lighthouse 0.15.2 / SDLC 0.34.0 adoption

This engineering update upgrades the published Lighthouse CLI from 0.15.1 to
0.15.2 and SDLC from 0.33.0 to 0.34.0. UI remains at its published 0.2.2 pin.
ProductShape, ArcShape, OpenSpec, product definitions and runtime behavior retain
their existing versions and contracts. The original foundation decision and
qualification remain historical evidence in [adoption](adoption.md).

## Package and workflow provenance

[Registry metadata](evidence/lighthouse-0152/registry-artifacts.json) records the
exact tarballs, SHA-512 integrity, licenses and source revisions. Both upgraded
packages identify `2154ba8f72ef8fbe9352c9d0a11353471829114c` as their `gitHead`.
The three downloaded tarballs matched their registry integrity before adoption;
their contents, package metadata and method provenance were inspected.

The installed CLI's `upgrade --scope all` regenerated its owned projections.
The SDLC installer refreshed the existing package-mode workers with
`package --with-completion --with-maintenance --with-unattended`, following its
preview with `--replace-reviewed --apply`. The pinned gh-aw v0.93.2 compiler
regenerated all seven worker locks. Workflow changes select SDLC 0.34.0; existing
stages, schedules, permissions, model profiles and independent pilot policy are
preserved. Compiler notices about newer action releases do not change the
selected package's action versions.

No repository variable, shared runner admission, provider credential, deployment
or model-server configuration is changed. Existing activation controls still
apply; adoption is not native worker qualification or production deployment.

## Operational methods and ownership

The original operational lock remains v0.2.1 at
`a759761f1ce17328a7b46e1836cfe2cec3510365`: eighteen skills and seventy files.
The SDLC method catalog still identifies `juangcarmona/skills` at
`9e712556cf157527961038f8962f81e909df1c44`. Its resource bytes match the existing
operational catalog. Neither that lock nor the runtime skill files are changed.
No retired toolkit source is adopted.

The initial upgrade preview preserved `LIGHTHOUSE.md` because its recorded hash
predated authority adoption. The verifier nevertheless recognized its content as
the current generated projection. Its complete contents were retained outside
the checkout, the generated file was removed, and a fresh reviewed upgrade plan
recreated it through the CLI. Comparison with the retained file showed only the
SDLC version line changed. The CLI updated ownership; no hash record was edited.

For subsequent upgrades, compare both ownership and generated content before
resolving a customized projection. Preserve any actual customization and use the
owner's generation route. Re-run the all-scope preview to establish idempotence;
do not replace ownership hashes merely to silence a conflict.

## Verification and integration evidence

The delivery PR records the reviewed revision, independent review, clean install,
complete `./run/check.sh` result and native current-head checks. Integration must
also record the actual merge SHA and its native push checks. These supervised
records do not establish deployment, real-model behavior or unattended execution.
