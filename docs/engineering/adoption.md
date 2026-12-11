# Living-product foundation adoption

For the later CLI 0.15.2 / SDLC 0.34.0 update, see
[Lighthouse upgrade](lighthouse-upgrade.md). The versions and evidence below
describe the original foundation adoption.

Candidate branch: `codex/living-product-foundation`, published as [PR #6](https://github.com/juangcarmona/herd/pull/6). Base: `6861b65ec0f5f57394411abfb03f099e7f44384d`. Initial product approval/apply, independent review and native CI are complete; owner integration remains pending. See the dated [current checkpoint](supervised-delivery.md#current-checkpoint-foundation). No application deployment, real model call, remote installation or serving change is included.

## Authority and package decisions

| Authority | Exact version | Decision and evidence |
| --- | --- | --- |
| Lighthouse CLI | 0.15.1 | Published registry artifact; gitHead 3521281334a4041270d7db3986373a2c3402fe24; replaces the brief's illustrative older baseline without downgrading an existing installation |
| Lighthouse SDLC | 0.33.0 | Same published source revision; existing 70 skill files match its packaged methods byte for byte |
| ProductShape CLI/core | 0.26.1 / 0.25.0 | Lighthouse's qualified pins; explicit .product/config.yaml selects PDaC v1alpha2 |
| ArcShape | 0.4.0 | Existing direct pin and canonical twelve-section layout preserved |
| Lighthouse UI | 0.2.2 | Packaged visual-theme guidance installed; current application CSS has not been migrated or certified |
| OpenSpec | 1.11.0 | Selected to match bridge 0.6.6's documented metadata contract; a preliminary 2.3.0 install was replaced before adoption |
| ProductShape OpenSpec bridge | 0.6.6 | Supported integration add/preview route; provider owns schemas, operation guidance and ownership metadata |
| Secretlint with built-in recommended preset | 14.1.0 | Exact direct pin; scans candidate tracked/new source inventory with normal secret masking |

See the [registry metadata](evidence/living-product-foundation/registry-artifacts.json), lockfile, resolved package tree and [evidence index](evidence/living-product-foundation/README.md). Selected Lighthouse and SDLC tarballs were inspected with npm pack; lockfile integrity and registry URLs bind installation. No unpublished branch or temporary source tarball substituted for a package. Provider licenses remain independent; packaged methods retain MIT licenses and Lighthouse-owned projections retain Apache-2.0 provenance.

## Supported adoption and ownership

The greenfield initialization preview refused all seventy pre-existing method resources even though their bytes matched. Its generated manifest was retained as the starting configuration; the supported reconciliation preview recognized every method as unchanged and created only missing managed paths. Lighthouse's installer owns projection hashes. No hash lock was hand-edited to conceal drift. ProductShape's CLI initialized an empty v1alpha2 authority; `lighthouse authorities --adopt-existing` then validated both providers and recorded exact versions without rerunning ArcShape initialization.

Herd retains the original .agents/skills.lock.json v0.2.1 / a759761f1ce17328a7b46e1836cfe2cec3510365 and all seventy operational files unchanged. Lighthouse's method source register records 9e712556cf157527961038f8962f81e909df1c44: the complete method projection nevertheless matches those same seventy bytes. These revision identities are not interchangeable. Additional lighthouse-* engineering methods are verified against their recorded Lighthouse hashes and excluded from compatibility build/publish outputs. The original source verifier rejects every unrecorded file and tampered resource.

Lighthouse owns lifecycle guidance and managed hooks/workflow projections. Existing AGENTS.md remains product-owned with explicit links. ProductShape owns model/change templates and integration files. ArcShape owns the canonical architecture structure. OpenSpec owns delivery schemas. Herd owns check integration, runtime source, policies and operational runbooks. Existing run/, deploy/ and deployments/ remain product-owned layout exceptions; no directory migration or new backend creator was applied. No global or personal agent settings were changed, and local Git hooks were not silently activated by the reconciliation route.

## Profiles and lifecycle readiness

The selected dotnet-backend and visual-theme profiles provide guidance and managed projections. Foundation success does not prove complete .NET-profile analyzer/layout adoption, application semantic-token migration, browser acceptance or human identity. React/TypeScript/Vite and BFF adoption were evaluated for a subsequent complete journey; no React source exists yet, so new TypeScript/lint/build/browser checks cannot be reported as executed. Existing console and definition browser receipts are historical evidence, not fresh candidate screenshots.

The supported SDLC installer was previewed in package mode with completion and Product Change workers. No optional router/worker was installed or compiled, and no runner, GitHub App, provider credential or automatic-implementation control was configured. The existing gh-aw executable reports v0.93.2, but availability alone is not native execution qualification. The baseline maintenance projection is installed with activation still gated; no activation variable was changed. No unattended/fast-forward/CI-repair/epic continuation was enabled. Existing source pin and published package lineage do not certify worker adoption.

Lighthouse labels capability v5 was planned and applied with its hash authorization to juangcarmona/herd, verified repository ID 1491140602. Missing catalog labels were created and existing labels preserved; no command-request label was used to dispatch work. The native tracker was searched before creating [epic #2](https://github.com/juangcarmona/herd/issues/2) and supervised issues [#3](https://github.com/juangcarmona/herd/issues/3), [#4](https://github.com/juangcarmona/herd/issues/4) and [#5](https://github.com/juangcarmona/herd/issues/5). Manual dependency links are not native Lighthouse epic acceptance.

## Product, architecture and delivery state

CHG-INITIAL’s forty recovered artifacts were approved by the owner and applied locally through ProductShape. CHG-COLLABORATIVE-HERD now contains thirty-five draft evolution artifacts after consolidating duplicate actors with the materialized baseline. The broader evolution remains unapproved. The owner separately authorized a first read-only trusted-LAN prototype; see product-decisions.md. Local apply does not establish merge acceptance. Provider validation reports warnings about unconsumed terms/rules, empty language boundaries and initial constraint impact; these are visible review gaps, not suppressed diagnostics. The recovery session is bounded to declared sources, not an exhaustive audit of every feature.

All twelve existing architecture sections remain intact. ADR 009 records local engineering adoption; a supporting target view distinguishes proposed communication and mission responsibilities from implementation. Primary design references and implications are recorded there without claiming installed MAF API compatibility or measured efficacy. Architecture citations now consume the locally applied baseline where relevant; current validation receipts record actual coverage.

The OpenSpec foundation change passes strict syntax validation. Its four product-dependent documents explicitly declare cited scope. After owner approval and local ProductShape apply, the foundation and prepared prototype specification have thirty-nine CLI-emitted canonical citations across eight documents with zero citation errors. Earlier PRODUCT065 failures are retained as historical evidence. The complete ./run/check.sh is rerun against the approved branch result; runtime, source and product evidence remain distinct.

## Verification and operational boundaries

See the revision/input-bound [evidence index](evidence/living-product-foundation/README.md) for actual commands, exit states and remaining limits. Runtime checks are separately available through npm run verify:runtime and retain all prior suites. CI invokes the full gate on candidate/main pushes and PRs. Native CI and an isolated adversarial review exposed reproducibility and verification defects; their corrections and regression evidence are recorded in [the review receipt](evidence/living-product-foundation/adversarial-review.md). Final hosted results remain revision-bound on PR #6; no required hosting check was enabled.

No new runtime collaboration, conversations, directory authorization, missions, Councils, user authentication or real approvals are implemented. The existing trusted-LAN human model, trusted host gateway, and absence of separately isolated privileged adapters remain security limitations. Real topology/WireGuard termination, current serving details and remote-node acceptance were not refreshed in this foundation slice. Historical operational receipts do not certify current deployment.

The next eligible work follows the [recorded owner decisions](product-decisions.md): complete owner foundation integration and refine the canonical product-cited delivery specification for the [first collaboration](first-collaboration-readiness.md). Worker provisioning/qualification and any real inference/deployment remain separate bounded tasks.
