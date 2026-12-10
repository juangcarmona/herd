# Candidate self-review

Method: pinned review-pr 0.1.2 from the unchanged operational method snapshot; .agents/skills.lock.json retains the full source pin and hashes. Scope: local engineering adoption based on 6861b65ec0f5f57394411abfb03f099e7f44384d, including new files, verification callers, compatibility packaging, ownership tests, provider projections, proposal/roadmap links and CI source. No independent reviewer was invoked.

## Corrected during review

- Compatibility MSBuild packaged every repository skill. Adding Lighthouse would have shipped engineering-only methods and broke the existing eighteen-skill assertion. Exclude Lighthouse-only paths from build/publish output and retain the original catalog assertion and exact seventy-file hashes. Release publish output was compared byte for byte with the original lock.
- The original source integrity verifier treated the new owned methods as arbitrary extras. Keep the original operational hashes authoritative; additionally require the exact engineering ownership hashes, while continuing to reject unrecorded files, arbitrary skills, tampering and symlinks. Seven behavior tests exercise these boundaries.
- A separately installed recommended Secretlint preset duplicated the preset built into pinned Secretlint 14.1.0. Remove that dependency and verify the configured built-in rule after a clean lock install.
- Keep the raw owner instruction document outside source control. Retain a product-intent summary and source hash, with typed proposed artifacts as the semantic authority.
- Correct the initial attempted citation-scope syntax and classify all four product-dependent documents as cited. Do not invent a human exemption, accepted artifact or digest; retain the resulting explicit blocking diagnostics.

## Disposition

The full ./run/check.sh now passes after owner-approved apply and current canonical citations; approved-complete-check.log retains the execution. Local runtime compatibility and engineering mechanisms have passing evidence. The overall candidate is not ready for integration: the earlier four-document citation blocker is resolved by owner approval and local apply (fifteen current citations), but the broader evolution is still draft, independent review and remote CI are unperformed, and merge acceptance has not occurred. This is a prerequisite gap, not evidence that the first collaboration has been implemented. Existing deployment limitations remain unchanged.
