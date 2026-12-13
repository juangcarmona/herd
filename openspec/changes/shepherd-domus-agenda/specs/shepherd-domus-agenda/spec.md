<!-- pdac-scope: cited -->

<!-- pdac:cite id="FR-DELEGATED-CHILD-AGENDA" digest="sha256:31966bfce8546c88bb71bb3841cac8b8186772efa202b7187a149b1336c4f27a" -->

<!-- pdac:cite id="BR-EXACT-GRANTS" digest="sha256:3c591f61727c3379805e3ed2c9b40294d3c17fca58a5dbb226f5209d42ce3fe8" -->

## ADDED Requirements

### Requirement: Typed delegated agenda reads

The trusted gateway SHALL bind DomusMind access to the kernel-authenticated
Shepherd principal and exact independent capability/node/resource grants. Only
authorized-child resolution and one-day agenda reads SHALL be exposed. Tokens,
identity selection, arbitrary HTTP and household writes SHALL remain outside the
model's tool interface. The requested Product Change remains draft and unapplied;
these delivery scenarios do not constitute product acceptance or live authority.

#### Scenario: An authorized selected-child read

- **GIVEN** verified prerequisites, adult delegation and exact independent grants
- **WHEN** Shepherd reads an explicit household-local date
- **THEN** only the selected children's permitted event projection is returned
- **AND** an empty result requires a complete successful authorized response

#### Scenario: Revocation and scope denial

- **WHEN** a grant is revoked, expired, bound to another household/member or missing
- **THEN** no family payload is returned or recovered from stored receipts
- **AND** attempted writes and caller-supplied identity arguments are rejected

#### Scenario: Unestablished household time zone

- **WHEN** the household's authoritative timezone source is not established
- **THEN** a relative-day agenda read is blocked before source access
- **AND** neither connector nor server timezone supplies a silent default
