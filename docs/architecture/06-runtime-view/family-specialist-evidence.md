---
title: Family specialist evidence selection
description: The optional DomusMind service boundary and its bounded Shepherd execution.
---

# Family specialist evidence selection

Direct Agenda, shared lists and the scheduled family digest are DomusMind
journeys. DomusMind alone receives Telegram updates and approves delivery.
Use the Herd endpoint only for a separately authorized specialist question
such as “Which commitments today appear to require travel?”. Shepherd selects
relevant rows from DomusMind's previously authorized projection. The reply
contains only original values from those rows.

## Request and result

Send one `POST /family/v1/synthesize` over the dedicated private HTTPS listener.
The DomusMind client validates the server name and chain and presents its
own client certificate. The request uses JSON and has a 16 KiB limit.

| Field | Contract |
| --- | --- |
| `protocol` | `herd-family/1` |
| `requestId` and `issuedAt` | Fresh UUID and UTC timestamp. Up to 60 seconds old and 5 seconds ahead. |
| `householdId` and `audienceId` | DomusMind household UUID and verified pairing UUID from current authorization. |
| `operation` | `agenda` or `lists` |
| `date` and `timeZone` | One household-local civil date and IANA zone for Agenda. Omit for lists. |
| `status` | `ok` or `incomplete` with 1–20 rows. `unavailable` with zero rows. |
| `question` | Original explicit specialist question, 1–320 characters on one line. |
| `rows` | Authorized titles. Agenda can include local `time` (`HH:mm`). Lists can include `parent` and `checked`. Titles and parent labels are single lines of at most 200 characters. |

Herd checks the certificate chain and the exact enrolled fingerprint,
household, audience and operation before reserving the UUID. It reserves
the request durably before calling the model. The replay file holds UUIDs
and expiry only. Herd rechecks the grant when the queued work starts and
after model completion. DomusMind
matches request correlation and checks the current audience and permissions
before Telegram delivery.

A successful response has `protocol`, `requestId`, `producer`
(`Herd · Shepherd`), `source` (`DomusMind`), `status` (`ok`, `no-match`
or `incomplete`), `executionId`, `model` and `text`. Attribution requires
a valid completed model selection. An empty source result can be presented
directly by DomusMind. The failure body contains only a stable `code`.
Wrong scope returns 403, replay returns 409 and input over 16 KiB returns
413. Unavailable evidence, local inference failure or invalid model selection
returns 503. On any failure, DomusMind can offer its separate direct read
under live authorization.

## Run and admission

The trusted gateway starts a ticket in the reserved `domusmind-family`
execution namespace. It charges the running Shepherd manifest's limits and
uses the shared Shepherd admission slot. Its loopback-only local profile
receives one request with a 512-token output limit and a 20-second execution
deadline. The model never receives the household or audience UUID, service
certificate, tool definitions or a general runtime command. The only model
output accepted is a unique array of in-range row indices. The endpoint
does not write to Pack or operator history. Audit records correlate the
service request UUID to the run ID, outcome and local usage.

## Deployment and rollback

Prepare a distinct private IP and port, a gateway leaf with server-auth EKU
and an accurate SAN, a dedicated CA and a separately enrolled DomusMind client
leaf with client-auth EKU. Mount the gateway key, leaf, CA and grant file as
regular service-owned mode-0600 files under protected directories outside
the checkout. Keep the DomusMind key in its trusted outbound client only.
In the operator runtime configuration, enable the optional object:

```json
{
  "familySynthesis": {
    "listenAddress": "<private IP>",
    "port": 17649,
    "certificateFile": "/PRIVATE/herd-family/server.pem",
    "privateKeyFile": "/PRIVATE/herd-family/server.key",
    "trustCertificateFile": "/PRIVATE/herd-family/ca.pem",
    "policyFile": "/PRIVATE/herd-family/grants.json"
  }
}
```

The grant file has `grants` entries with `certificateSha256` (hex hash of the
client leaf DER), `householdId`, `audienceId` and `operations`. The client
certificate receives a single household and audience tuple. Keep the port
reachable only from the DomusMind workload network. The local inference
profile must use a loopback IP and carry no provider credential. Keep the
existing state volume across restarts. Remove a grant by atomically replacing
the policy file. Disable the endpoint by removing `familySynthesis` and
restarting through the coordinated deployment runbook. Leave the family
poller and schedule in DomusMind.

## Qualification

```bash
npm ci --ignore-scripts --no-audit --no-fund
python3 run/build_skill_catalog.py
dotnet build src/Herd.ControlPlane --nologo
env -u TMPDIR PYTHONPATH=tests python3 -m unittest -v test_family_channel_integration
# Explicit one-call smoke with synthetic evidence and the approved local route
env -u TMPDIR PYTHONPATH=tests python3 tests/test_family_channel_integration.py --real-model
```

The [process tests](../../../tests/test_family_channel_integration.py) exercise
the real gateway and isolated clients over localhost mTLS. The optional smoke
uses the approved local model. Live enrollment, DomusMind recipient
authorization and Telegram delivery require separate connected evidence.
