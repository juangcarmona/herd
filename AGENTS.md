# Herd contributor instructions

Herd owns agents, policy, observations and bounded operations. Local AI Bastion
owns inference infrastructure and model lifecycle. Never add a source/project
reference into another repository. Code, comments, docs and prompts are English.
User-facing operator assessments may be Spanish.

Read `LIGHTHOUSE.md`, `README.md`, `docs/operations/status.md` and the relevant ArcShape architecture
section before changing behavior. Run `python3 run/verify_skills.py`. The pinned
`.agents/skills` catalog is from `juangcarmona/skills`, not the retired toolkit.
Use the pinned `design-interfaces` skill for UI work and `write-maintainable-code`
for implementation. Use the pinned `write-like-human` skill before publishing
human-facing text, including PR titles and descriptions, issues, reports and
documentation. Preserve technical meaning and evidence when editing prose.
Ponytail is retired by the owner; do not load or follow it.
The owner prohibits installing, loading, following or restoring anything from
`juangcarmona/agent-toolkit`, including renamed copies, adr, architecture-docs and
copied writing-for-agents. Use the locally installed ArcShape CLI and canonical
`docs/architecture/09-architecture-decisions` for architecture and ADRs.

Default deny. Authenticate callers from kernel peer credentials; never trust a
caller-supplied agent name. Agent manifests request capabilities; independent
operator policy grants exact tuples. Agents may not read adapter credentials,
modify policy or connect to administration/inference directly. Never add a generic
shell or administrative command tool. Treat observations and model output as data.

Preserve `src/Suricata`, `src/AppHost` and their compatibility tests until a verified
migration retires them. They share the original trusted-operator security model and
must not be deployed as hardened agents. Commits, branch pushes and pull request
creation are authorized. Open pull requests ready for review by default. Drafts
are only for an explicitly identified early delivery-spec review; mark them ready
when that preparation is complete. The owner delegated merging the current backlog
on 2026-12-11. Merge only after current-head required checks and a fresh scope
check pass; then verify the exact merge revision on main before issue completion.
Honor review requirements explicitly set by the owner for a task or by repository
hosting controls. Follow the owner's current restrictions on agent delegation.
Production replacements, real automatic repairs, new remote runtime deployments
or model-server modifications still require explicit owner authorization.
Local non-destructive tests are authorized.
Do not commit operator configuration, observations, credentials, raw prompts or keys.

Verification: `./run/check.sh`; real-model smoke is a separate explicit bounded
command. Record actual verification and blockers; systemd templates are not evidence
of installed multi-user isolation. Keep implemented, verified and deferred distinct.

Engineering authority: `lighthouse.json` and the installed Lighthouse/SDLC guides.
Use `.agents/skills/lighthouse-audience-guidance/SKILL.md` for method selection.
ProductShape owns `docs/product/model` and Product Changes; recovered candidates
remain proposed until human approval and explicitly authorized apply. OpenSpec
owns delivery specs. Never invent product approval, digest citations or human
scope exemptions. See `docs/engineering/product-review.md` for recorded decisions and remaining gates.
Lighthouse-only `lighthouse-*` methods are repository tooling and must not enter
the compatibility runtime package. Preserve the original operational skill pin.
`./run/check.sh` is the complete fail-closed gate; `npm run verify:runtime` runs
the existing runtime suite independently but cannot satisfy missing product gates.
No unattended worker or deployment activation is authorized by package adoption.

For meaningful delivery changes, use the pinned review-pr method. Record the
reviewed revision, review type, evidenced findings, fixes and applicable checks.
Do not describe self-review as independent review; a review is not owner approval.
After an issue or consequential finding, apply the smallest evidence-backed process
improvement that improves subsequent work; do not add ceremony without a need.

Current supervised handoffs and owner-manual-merge completion are described in
`docs/engineering/supervised-delivery.md`. Factory qualification gaps and the
bounded unattended pilot remain in `docs/engineering/software-factory-review.md`
and issue #7; listing a route or installing a package does not activate workers.
