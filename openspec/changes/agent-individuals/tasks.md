<!-- pdac-scope: cited -->
<!-- pdac:cite id="FR-AGENT-INDIVIDUAL-CATALOG" digest="sha256:17e00defe98cbc9907d47d49b0e308fb26c2a84ec9d2fe3f3165c96cd9b55afc" -->
<!-- pdac:cite id="UC-MANAGE-AGENT-INDIVIDUAL" digest="sha256:5312f82065419aab6f3ca465566be1310298a8e2b8f9a6bd68883060322b19f4" -->

## 1. Product and architecture

- [x] Record the owner's bounded approval and apply CHG-AGENT-INDIVIDUALS through ProductShape.
- [x] Record SQLite migration, snapshot/version and archival decisions in canonical ArcShape documentation.

## 2. Implementation

- [x] Persist catalog data transactionally and preserve the legacy recovery source.
- [x] Separate species, profile versions, presentation and stable individual identity.
- [x] Add operator console/API workflows while preserving exact grants and activation separation.

## 3. Verification and review

- [ ] Run the complete repository gate and changed-behavior process/browser checks.
- [ ] Inspect desktop/mobile light/dark renders and fix material findings.
- [ ] Record revision-bound self-review, fixes and verification; refresh affected citations.
- [ ] Open a ready pull request with current revision evidence and explicit production limits.
