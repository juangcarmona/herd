# Independent foundation review

PR: https://github.com/juangcarmona/herd/pull/6. Initial reviewed head:
`f15aea684364e998a31969ef87c858fc234dca69`, base
`6861b65ec0f5f57394411abfb03f099e7f44384d`.
The reviewer used a separate detached checkout and the pinned review-pr method.
No runtime deployment, model requests, permissions changes or merges were performed.

## Reproduced findings and corrections

- Fresh checkout lacked the mandatory `infra/` boundary. Both initial hosted
  verification workflows failed there. `81298e3` adds a tracked layout README.
- ProductShape returns success for stale citation warnings when unrelated model
  warnings remain nonblocking. Herd now checks the official JSON citation report,
  requiring current, classified delivery grounding. Real-provider regression
  cases cover current citations, stale digests, unknown references and an
  unclassified proposal. The existing model warnings remain visible.
- Secretlint applied Git ignores a second time and skipped force-tracked key
  paths. The scanner now disables Secretlint Git ignores after selecting Git's
  tracked/new nonignored inventory. A temporary Git regression fixture proves
  ignored untracked synthetic keys stay excluded and tracked ones fail.

These defects became targeted regression checks rather than a larger process
checklist. Contributor guidance now authorizes commits, branch pushes, draft PRs
and isolated reviews, with approval and merging reserved to the owner.

## Dependency and verification follow-up

Pinned authority packages remain unchanged. Narrow overrides select cross-spawn
7.1.2, DOMPurify 3.5.0 and Mermaid CLI's KaTeX 0.18.10; lockfile registry URLs and
integrity bind the resolved bytes. Mermaid CLI consumes KaTeX's stylesheet, whose
export remains available; Mermaid itself already resolves this KaTeX version.
`npm audit --json` reports zero advisories after these overrides. Sanitizer and
math-rendering smoke checks pass. This audit is time-bound, not proof of absence
of vulnerabilities.

The full local check passed: 234 .NET assertions, 88 Python tests, operational
skill hashes, authority/model checks, 39 current citations across eight documents,
strict OpenSpec validation, architecture links and source secret scanning.
The independent initial review also verified all 40 applied product artifacts
against their approved proposed bytes and all 70 compatibility skill hashes.

An optional whole-site ArcShape render exposed missing Mermaid titles. The new
collaboration diagrams now have titles; the full reader build remains blocked by
an older untitled diagram in `05-building-block-view/README.md`. This is separate
from the passing architecture structure/link/citation gate. Final revision review
and native CI outcomes are recorded on the PR; local checks do not imply those
outcomes or owner acceptance.
