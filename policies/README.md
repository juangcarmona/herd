# Independent grants

The operator-owned runtime configuration grants exact capability/node/resource tuples per kernel UID. Manifests request capabilities; they cannot grant them. The example uses placeholder UIDs 62001–62004: replace them with actual dedicated account UIDs. Do not run that policy as the interactive operator or give multiple agents one UID. No wildcard scopes or policy reload API. Invalid/missing policy aborts startup. Restart the gateway deliberately after reviewing changed policy. Simulation grants exist only in automated fixtures.
