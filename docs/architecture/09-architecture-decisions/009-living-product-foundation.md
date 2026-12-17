# ADR 009: Adopt published engineering authorities without replacing Herd

Status: implemented locally; candidate for review and integration. This is an engineering decision under the owner's adoption mandate, not human acceptance of a product baseline or deployment.

## Context

Herd already has a working .NET/MAF runtime, isolated AgentHosts, exact policy, bounded inference, consoles and ArcShape 0.4.0 architecture. It lacks a canonical ProductShape baseline and Lighthouse lifecycle. Reinitializing the application or architecture would discard useful evidence and ownership.

## Decision

Pin npm Lighthouse 0.15.1 / SDLC 0.33.0, ProductShape CLI 0.26.1 with explicit PDaC v1alpha2 and the existing ArcShape 0.4.0. Use the supported reconciliation route for byte-identical pre-existing skills and `authorities --adopt-existing` after ProductShape initialization. Keep package-lock.json and package provenance.

Use OpenSpec 1.11.0 with ProductShape integration-openspec 0.6.6, matching the integration's documented metadata contract. Keep initial recovery in native CHG-INITIAL and future evolution in a separate unapplied draft. OpenSpec owns delivery specs; ProductShape remains the sole product authority.

Select dotnet-backend and visual-theme guidance. React/TypeScript/Vite and BFF guidance are evaluated for the first future web journey, not retrofitted into working consoles in this increment. Existing `run/`, `deploy/` and `deployments/` remain product-owned layout exceptions; no bulk source move or creator invocation. No operational grants, private configuration, serving profile or deployed application is changed.

## Alternatives

Retaining only ad hoc documentation would not satisfy the requested lifecycle. Running greenfield creators would conflict with existing implementation. Adopting unpublished source would lose registry provenance. Replacing the complete runtime/frontend before product acceptance would combine unrelated risks.

## Consequences

The owner-approved initial product model is applied locally. Acceptance merge remains separate. Independent review, native worker qualification, enforced hosting checks and user identity remain separate gates. The foundation verifier validates structural adoption, not complete .NET-profile conformance or runtime readiness. Compatibility packaging excludes Lighthouse-only methods; both method authorities retain exact integrity checks. Automation is not enabled.

## Evidence

See [adoption evidence](../../engineering/evidence/living-product-foundation/) and [roadmap](../../engineering/roadmap.md). Existing ADRs and runtime security invariants remain in force.

## Applied baseline references

<!-- pdac:cite id="CON-INFRASTRUCTURE-INDEPENDENCE" digest="sha256:ff69f3f7c95a39b0623a28368de9e4da8d3c3baa1260315327bbbbeda432608d" -->
<!-- pdac:cite id="CON-NO-REAL-MUTATION" digest="sha256:2ea91f19a423f6298c1891bbb634204b5d14946fca0eb12b1b8c28981c72a6c4" -->

The later owner-approved conditional-maintenance exception is defined in
CHG-CONDITIONAL-MAINTENANCE and [ADR 012](012-conditional-maintenance.md). It does not grant this document's engineering or read-only collaboration workflow any cleanup authority.
