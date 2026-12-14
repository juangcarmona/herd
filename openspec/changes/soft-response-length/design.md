<!-- pdac-scope: cited -->

# Response length and execution safety

## Decision

Nullable generation and aggregate token settings mean no Herd-imposed token ceiling. The SDK and gateway omit both max_tokens and max_completion_tokens when unset, including caller-supplied values. Explicit non-null operator settings retain their existing enforcement. Actual provider usage remains measured; unknown usage is not reported as zero. Reservation counters account for admitted input bytes and any explicit output reservation; they are not a prediction or upper bound for uncapped output.

## Presentation

The context asks agents to lead with a concise conclusion and add useful details. Summary sentence count, sentence length, delegation length and detail length are stylistic guidance. Valid complete JSON above those preferences is accepted. A finish_reason of length still reports a provider-truncated response; malformed JSON is not repaired or presented as complete.

## Operational envelope

The collaboration message envelope is 64 KiB, matching the existing individual history envelope in the common ASCII case. This finite transport/storage guard is independent of generation token settings. Timeouts, input envelopes, shared inference admission, model/tool counts, cancellation quarantine, exact grants and peer identity are preserved.

## Deployment and rollback

Source changes do not replace operator overrides. A supervised local promotion must back up the stopped gateway state and catalog, clear only the two token settings in active/draft manifests, and preserve instructions and every other field. Restore the prior source, image, compatible runtime configuration and catalog together on rollback. Keep any requests accepted after promotion; older defaults may reject a newly retained collaborative message above their old envelope, so preserve the new state and use the stopped pre-promotion snapshot only as explicit data recovery.

<!-- pdac:cite id="FR-RESPONSE-BREVITY" digest="sha256:231c8a3be010b8efbe74d6ff046d02789ecbaf22a377635b054b75483a0cde27" -->
<!-- pdac:cite id="BR-DELEGATION-BUDGET" digest="sha256:39663cb016cec81260079fc237e8f7b7ef9b4a0c6e0af72e58692d6695fc18f7" -->
