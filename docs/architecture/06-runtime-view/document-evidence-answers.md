---
title: Household document evidence answers
description: Proposed personal document answer flow, permission checks and qualification.
---

# Household document evidence answers

The proposed flow supports a personal question from Documents across the library that the current member can read. A single selected PDF with extractable text bounds the first synthetic experiment. The member can optionally narrow the scope to a PDF. Ordinary search remains available with its current cited passages. A new question uses fresh evidence with no durable conversation context. The first scope is the [Product Change](../../product/changes/active/chg-document-evidence-answers/change.md). [ADR 016](../09-architecture-decisions/016-document-evidence-answers.md) records the interface decision.

## Ownership and admission

| Boundary | Responsibility |
| --- | --- |
| DomusMind Documents | Own original bytes, file revisions, ACLs, user-visible document and page metadata, and the grant for local inference. Authenticate the requester, select the authorized document and destination, revalidate eligible revisions and issue trusted citations. Apply current authorization again on citation open or download. |
| Yaker | Return restricted passages for the exact authorized source and index revision pairs. The reader grant and restricted search enforce admission on the indexed projection. Yaker never receives Herd service credentials and does not decide which member can read an original. |
| Herd ControlPlane | Authenticate the DomusMind machine client against a dedicated mTLS enrollment. Match the exact client, household, typed audience, purpose and contract version against independent operator policy before admission. Do not derive a user identity from a certificate or take audience claims from the question. |
| Shepherd and local inference | Use bounded, single-attempt local inference over the question and its admitted excerpts. Model inputs are data, including content that looks like instructions. The run carries no lookup, tools, agent collaboration, file access or publication authority. Allow only the profile approved for document processing and use no cloud fallback. |

In web, DomusMind derives a personal audience from the authenticated member, household and authorized delivery context. Its service grant and attempt binding need an independently approved representation. The web session has no Telegram pairing assumption. A future Telegram disclosure must separately verify pairing generation, the live roster, its current members' rights to each included revision and explicit group consent. An Asset association confers no document access. Sharing with the household and disclosure to a Telegram roster represent separate purposes. Define whether a future household preset covers today's members or later joins, and the effect of departures, ownership changes and revocation. Group disclosure also needs a rule for joins, departures and re-consent to a replaced revision. Existing defaults or controls for Agenda do not settle these decisions.

## Request and result behavior

Use a contract for one fresh request. DomusMind supplies bounded question text, bounded permitted excerpts, request correlation and expiry, intended purpose and the authorized scope for admission. It binds its attempt to the exact supplied evidence and its destination. Each passage gets an opaque reference valid only for that attempt. Real document IDs, page maps, URLs, filenames, original bytes and user identity stay with DomusMind. Give Herd only question context necessary to answer, including the resolved household-local civil date where relevant. Use the permitted library if the member did not name a document. Ask for clarification when the intended date or sources cannot be resolved from the question and authorized evidence.

Herd rejects unsupported versions, malformed or oversized evidence, scope mismatch, stale attempts and replay before inference. It rechecks admission when execution starts and before returning. Reserve bounded replay metadata before processing. A repeated or uncertain request produces no cached answer. A fresh attempt requires new retrieval and authorization through DomusMind. Cancellation, timeout or provider failure produce a bounded failure outcome without the question or excerpts. Durably retain only the metadata needed to correlate, bound and diagnose an execution. Exclude question, excerpts, model output and generated answer from Pack, operator history, logs, traces and model-serving telemetry. Include the same exclusion in the collector and approved serving-profile review.

A successful result carries verified request correlation, source, model and execution provenance. It reports supported facts with references from the admitted attempt, and distinguishes complete, partial and insufficient answers. An admitted reference alone does not establish that the adjoining sentence is true. For the first slice, have the model identify short literal evidence spans. Verify the spans against the admitted excerpts and render them as text. Canonical date and time fields belong to a separate use case. Free text from a model cannot be used as a URL, citation label, command, HTML or unsupported claim. Unknown references, out-of-range spans, invalid structure and contradictory or unverified claims result in withholding that answer or marking the field insufficient, according to the agreed failure contract. Evaluate semantic support for each requested field on the local model before widening the question set.

DomusMind resolves display title, file revision and page links from its own map. It performs one current authorization check before releasing the complete answer and checks **all** revisions supplied to inference, including those absent from the final citations. A response may have used any of those passages. On any narrowing, timeout or uncertain eligibility, withhold the draft. A new request may retrieve against the narrower scope. Do not stream model output ahead of the delivery check. Recheck access separately when the user opens a citation. This check occurs at the server release boundary and cannot retrieve a response already disclosed.

```mermaid
sequenceDiagram
  actor R as Signed-in reader
  participant D as DomusMind Documents
  participant Y as Yaker restricted reader
  participant H as Herd ControlPlane
  participant M as Approved local profile
  R->>D: Ask in Documents with optional PDF selection
  D->>D: Check personal audience, voluntary intent, eligible sources and date
  D->>Y: Retrieve over exact permitted source and revision pairs
  Y-->>D: Candidate passages with revision and line positions
  D->>D: Recheck current evidence and assign attempt-local references
  alt Eligible evidence and inference consent
    D->>H: Bounded authorized evidence over mTLS
    H->>H: Exact admission, replay reservation and bounded run
    H->>M: Read-only question and data excerpts
    M-->>H: Supported spans or insufficient information
    H-->>D: Validated result and execution provenance
    D->>D: Revalidate audience and every supplied revision
    D-->>R: Authorized answer plus server-resolved page citations, or safe status
  else No usable evidence or inference unavailable
    D-->>R: Clarification, OCR status, or independent authorized search
  end
```

A scan without extractable text remains a readable original for an authorized member. Explain the missing OCR capability from the actual extraction status. Do not interpret indexing failure as a scan or a scan as proof that a fact is absent. Only admit active, current searchable revisions. The pickup time, meal contents, date, place and RSVP deadline each need their own supporting evidence. Conflicting or incomplete input must not yield an invented fact or date. The specialist never schedules an event. A later feature could propose an Agenda entry for a person to review and approve in context.

## Adoption and open decisions

- Keep the first view inside Documents. DomusMind owns removing Inbox and Chats and replacing useful note, proposal and human-review journeys in context. Inventory the current Inbox note/proposal workflows and the Chats family assistant (`@dm`) before retiring any entry point. PDF questions must not depend on either screen. Telegram remains a separate route with its receiver and current publication. If document questions are accepted for that channel later, choose an intentional document interaction with its own grants. Expanding one keyword expression does not supply that product contract.
- Resolve the disposition of Herd #71 before depending on its implementation in a delivery change. Agree the exact request and result representation, admission tuple for the personal web audience, consent and revocation implementation, reference-to-span encoding and per-attempt budgets. Determine who may opt in an explicitly shared document and when an eligible revision expires during a request.
- Configure a separate grant on a private workload route under service-owned mTLS and clock synchronization. Reuse the existing broker and metadata-only audit. Use isolated synthetic processes first. Independently validate the deployment profile and collector without copying temporary pilot credentials or operating the family receiver.
- Estimate the selected-PDF web qualification slice at two to four engineering days across Herd and DomusMind after contract agreement and a reachable local profile. Allow roughly a day for the bounded operation, a day for the authorized Documents flow, and one to two days for connected tests and correction. This is a planning estimate for that first slice. Library-wide validation, OCR, Telegram group disclosure, navigation retirement and production rollout need their own estimates and acceptance.

## Qualification plan

A separate synthetic probe sent the known excerpts to the approved local serving profile. The missing bank account yielded insufficient information. The two-field wedding answer had literal supporting excerpts, but strict date validation rejected added text in the field. Asking for date granularity explicitly passed the same expected facts. Validate canonical field values separately from literal citation support. This evidence covers local extraction only.

Evidence available on the e7 candidate is retrieval at 393 px through the normal upload and search UI with local BGE embeddings. Both synthetic PDFs indexed. The expected passage was ranked first for primary school meal time (13:30), ceremony date and time (15 May 2027 at 18:00), location (Toledo), and RSVP (30 April). The question asking for a gift bank account returned passages despite the absent fact. No generated answer was present. Use these synthetic cases and receipts for a comparison at the same UI boundary.

| Scenario | Future observable result |
| --- | --- |
| School timetable and menu | Show 13:30 for the supported primary school timetable question. In a separate menu fixture with adjacent dates, answer what is served on the requested civil day. Only the matching date and supported dishes appear with correct pages. |
| Authorized library | A signed-in reader can ask without selecting a document after seeing the local processing explanation. DomusMind restricts results across sources and identifies each cited revision. No extra per-document prompt is imposed when the operation is already allowed. |
| Wedding invitation | Return the supported ceremony day, time, place and RSVP deadline with server-resolved citations. An omitted or disputed field is explicitly identified. |
| Missing bank account | Retrieval can still produce ranked passages. The generated answer reports insufficient information and supplies no bank details or fabricated citation. |
| Extraction and provider failures | A PDF lacking extractable text explains OCR is needed. A pending, stale or unavailable index has its own status. With Yaker or the local model unavailable, give the appropriate bounded status and preserve independent authorized reads. |
| Untrusted evidence and invalid output | An embedded instruction cannot initiate a tool call, alter authority or write data. Reject external or cross-attempt citation IDs, unsupported spans, changed values and attempted unsafe rendering. Check these with a model double and the actual approved local profile. |
| Access changes and audience isolation | Deny a different client, household, purpose or audience before model dispatch. Prove a private document linked to an Asset stays private. Narrow access, replace a supplied revision or revoke consent after retrieval, during inference and before release. Verify that neither the draft nor unauthorized links are sent. Exercise a non-cited supplied revision too. Test a valid personal grant with an attempted group destination. Time out the final authorization check and verify that nothing is released. |
| Replay and privacy | Retry after restart, exercise timeout and lost response, confirm one run per accepted attempt. Scan Pack, audit, application logs, traces and model-serving telemetry for fixture body markers and verify content-free correlation. |
| Compatibility | Run current Agenda/list specialist tests and a direct Agenda, list and Documents journey with the new route disabled or unavailable. Use isolated services and the existing synthetic transport. |

Run contract and native authorization tests first with deterministic doubles. Run a connected test with real DomusMind, restricted Yaker retrieval, Herd over mTLS and the actual authorized local profile using those synthetic PDFs. At the 393 px browser width, verify the answer, insufficient-information state and that each citation opens the authorized current page. Record exact source revisions, real-model results, request and execution correlation, and the destination authorization outcome separately from transport and model-double tests. Publishing or operating a production trial requires its own approval and protection for the scheduled family send.

## Candidate implementation

Draft #72 implements `POST /family/v1/document-answers` on a dedicated mTLS listener. Set the optional `documentAnswers` runtime object with `listenAddress`, `port`, `certificateFile`, `privateKeyFile`, `trustCertificateFile` and `policyFile`. The optional `allowPrivateNetwork` flag defaults to `false` and the listener requires a literal loopback address. Setting it to `true` also permits one literal RFC 1918 IPv4 address in dotted decimal. It rejects wildcard and public addresses, hostnames and alternate IPv4 encodings. See the [proposed private deployment](../07-deployment-view/README.md#proposed-family-document-service).

Keep the `local` profile on the approved direct loopback `qwen4-ninfer` service. Keep the existing `familySynthesis` listener and policy independent. DomusMind uses its own `HerdDocumentAnswers` option section and a read-only mount for its private client files. This candidate uses the existing Shepherd queue and budgets under the `domusmind-documents` execution principal, with one request and a deadline of up to 15 seconds.

Use the [consumer fixture](../../../tests/fixtures/herd-document-answers-v1.json) for `herd-documents/1` request and response examples. The request names the personal audience by the current MemberId UUID resolved in DomusMind. The [group fixture](../../../tests/fixtures/herd-document-answers-telegram-group-v1.json) uses `telegram-group` with the current pairing UUID from DomusMind. The private policy has a `grants` array. Each grant binds `certificateSha256` (lowercase SHA-256 of the DER leaf), `householdId`, the exact audience kind and UUID, and `purpose` `document-answer`. A personal grant never matches a group, even when the UUID is identical. DomusMind owns group admission, evidence ACLs and revisions, and the final delivery check. A group grant needs separate enrollment. Keep the listener configuration and its CA, key and policy under protected service-owned paths. Update the policy by atomic replacement. Herd rechecks it at model dispatch and before response.

Send only a fresh attempt and at least one authorized excerpt. DomusMind can handle an empty authorized result without invoking Herd. The envelope carries no household civil date. A relative question such as “what do they eat today?” must be restated with a concrete date. Herd returns `422` with `code: concrete-date-required` for common relative phrases before reserving an ID or invoking the model. DomusMind can prompt for a date before retrieval. Herd validates up to six excerpts totaling 12 KiB UTF-8 and a 2 KiB question. A request can be valid for up to 60 seconds with 5 seconds of allowed clock skew. Herd reserves replay IDs durably before inference and retains only IDs and expiry in the replay store. It returns up to four literal spans, each limited to 320 UTF-8 bytes, with admitted evidence IDs and server-generated provenance. An empty selection produces `insufficient_evidence`. Wrong scope, replay, invalid input and provider failure return bounded error codes. When the document principal exhausts its configured Shepherd run budget, Herd returns `429` with `code: run-budget-exceeded` before calling the model. DomusMind validates the correlated reply, rechecks every supplied revision and builds page citations from its own map.

Run the isolated, synthetic process suite and one bounded local-provider call:

```bash
python3 run/build_skill_catalog.py
dotnet build src/Herd.ControlPlane --nologo
env -u TMPDIR PYTHONPATH=tests python3 -m unittest -v test_document_listener_configuration test_document_answers_integration test_family_channel_integration
env -u TMPDIR PYTHONPATH=tests python3 tests/test_document_answers_integration.py --real-model
```


## Revision-bound synopsis operation

`POST /family/v1/document-synopsis` uses `herd-document-synopsis/1` on the existing private mTLS listener. It is disabled unless `documentAnswers.enableSynopsis` is true. Its independent grant has purpose `document-synopsis` and audience `{kind: document-worker, id: householdId}`. An existing document-answer grant remains insufficient. The certificate and household policy are checked before dispatch and again before returning; request IDs are reserved as replay metadata without retaining content.

The operation accepts either at most 64 KiB native text or up to eight base64 PNG pages, each with a 1600-pixel side limit and 1 MiB encoded-image byte limit, with at most 4 MiB decoded images and 6 MiB HTTP request bytes. A JSON schema and independent output validation enforce ready/unreadable states and a synopsis of at most 240 characters. Model output never becomes a source quote. Requests use the existing Shepherd profile, shared inference admission, ledger and operator budgets; oversized input cannot silently enlarge those budgets. The local profile must be the approved qwen4-ninfer route. There is a 45-second run deadline and no retry inside the attempt.

DomusMind owns rasterization, document lifecycle and the last authorization/version check before persisting a description. Herd has no original-file volume, tools, Pack history or human delivery authority on this operation. Enrollment and model-size/input/reservation budgets need explicit configuration for the desired page budget. Client migration can precede server activation: an unavailable operation leaves original retrieval and human description available.
