# Agent skills

Herd vendors the complete 18-skill collection from [juangcarmona/skills v0.2.1](https://github.com/juangcarmona/skills/tree/v0.2.1), commit `a759761f1ce17328a7b46e1836cfe2cec3510365`. The annotated release tag resolves to that commit. Files under `.agents/skills/` retain their individual MIT licenses, versions and supporting resources. `.agents/skills.lock.json` records the source identity and each file's SHA-256. `python3 run/verify_skills.py` rejects missing, modified, additional or symlinked files. Hashes establish snapshot consistency, not agent behavior.

## Repository catalog

The project-local installation is available to coding agents working in this checkout. Codex will discover the installed skills on the next turn in this project; this turn read selected skill files explicitly. Other providers need their own supported project-discovery mechanism. [AGENTS.md](../AGENTS.md) points to this catalog without loading all instructions into every task.

| Area | Skills |
| --- | --- |
| Repository preparation | `prepare-repo-for-ai` |
| Product and backlog | `manage-product`, `refine-backlog`, `assess-readiness` |
| Analysis and design | `analyze-problem`, `design-architecture`, `design-software`, `design-interfaces` |
| Implementation and quality | `write-maintainable-code`, `plan-quality`, `verify-change` |
| Reviews and delivery | `review-code-security`, `propose-code-security-guardrails`, `review-pr`, `create-pr` |
| Communication and learning | `write-for-llms`, `write-like-human`, `improve-process` |

ProductShape and ArcShape remain the owners of their respective contracts when installed. These method skills do not silently install either package or introduce a mandatory pipeline. The retired `agent-toolkit` repository and its copied skills are prohibited.

## Herd runtime

The build copies the pinned catalog into `skills/` beside the application binaries. Microsoft Agent Framework 1.28.0 loads only the directories selected for each registered role through its native `AgentSkillsProvider`. It exposes `load_skill` and `read_skill_resource` progressively. These two tools can read the trusted packaged catalog without an approval roundtrip. No script runner is supplied; script discovery is explicitly disabled, including the bundled text-checking script. Runtime resource reads are limited to Markdown files. The native source checks resource containment and rejects symlink escapes.

| Roles | Available runtime skills |
| --- | --- |
| Suri, Hawk | `analyze-problem`, `write-like-human`, `write-for-llms` |
| Castor, Raven | `analyze-problem`, `plan-quality`, `verify-change`, `write-maintainable-code`, `write-for-llms` |

The other catalog skills remain available for repository work. The runtime has no code-editing tools; implementation skills can help prepare a repair, but cannot apply it. Skills supply methods and do not alter permissions, retrieve credentials or run commands. The separate `/inspect` workflow and scheduled Python observer do not load this catalog. Registered tools or a passing discovery test do not prove that a model selected a skill in a particular response; inspect actual tool events.

## Reviewed updates

Resolve the intended release to its commit in the source repository. Review changed skill instructions, references, scripts, licenses and provenance; do not adopt unpinned `main` or restore retired material. Install into a temporary directory with the official skill-installer helper and its `--repo juangcarmona/skills --ref COMMIT --path skills/NAME --dest PATH` arguments. Compare with the vendored directories, preserve intentional customizations, and replace only the reviewed snapshot.

Regenerate the lock file's release, commit, per-skill version and file hashes from the reviewed snapshot. Run the repository checks in AGENTS.md. Rebuild and restart a disposable runtime to verify discovery and a bounded real tool call before deploying. Copying skills into the source does not update a running release. There is no automatic updater or global user-skill modification.
