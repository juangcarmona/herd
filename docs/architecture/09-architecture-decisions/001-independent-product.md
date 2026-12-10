# ADR 001 — Independent product and migration

Status: accepted.
Date: 2026-12-10.

The working PoC couples agent behavior with a local-model infrastructure repo.
Extract only application code, tested collectors, examples, relevant docs and
pinned skills; record hashes of actual working files, including uncommitted source.
Retain existing namespaces until the extracted baseline passes its original tests.
Keep the deployed original operational; new code uses Herd names and one solution.

Local AI Bastion owns inference services/model lifecycle. Herd consumes their API;
there are no cross-repository project references or model download/start scripts.
This preserves behavior and rollback while avoiding a rewrite. The cost is a
clearly marked legacy compatibility application until replacement is qualified.
