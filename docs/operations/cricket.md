# Cricket: conference discovery

Cricket is an independently authenticated Herd specialist. The owner requested
implementation and daily research around 03:00 on 2026-12-12. Its first mission
discovers CFPs, evaluates thematic fit and queues Telegram notices. Automatic
applications and further missions are outside this authorization.

## Schedule and operator experience

The research timer runs at **03:00 Europe/Madrid**, including daylight-saving
changes. A separate daytime timer checks notices every fifteen minutes from
09:00 through 21:45 Europe/Madrid. The sender also enforces quiet hours itself;
a delayed persistent timer cannot publish during the night. Delivery time is
distinct from research time. The owner can change these settings without changing
the inference server. Neither timer is installed by package adoption.

Each notice identifies Cricket, the event, indexed location, verified primary
deadline, CFP link, suggested topic fit and possible talk title. Logistics and
availability stay explicitly unconfirmed. Plain-text notices contain no submission
buttons or implied application approval. The paired group is checked as private
before every send by the existing Telegram sender. Group members can read notices.

## Discovery, evidence and limits

The collector reads [developers.events](https://developers.events/) and current/
next-year general, DevOps, leadership and data indexes from
[confs.tech](https://github.com/tech-conferences/conference-data). Index closing
dates are discovery hints. The first slice verifies only public **Sessionize**
CFPs: the exact primary closing instant and submission availability must be found
on the public page. A different platform, inaccessible page, ambiguous deadline or
closed CFP is not promoted to a verified open recommendation. No Sessionize account,
private recommendations, submission API or universal CFP directory is claimed.

One run makes at most nine index requests and twenty primary-page requests, each
with a timeout and size limit. Topic-ranked candidates and a rotating tail avoid
permanent exclusion of broadly named events. At most six verified candidates reach
the model, and at most three recommendations enter the outbox. Coverage is bounded;
this is not exhaustive discovery or a guarantee of application eligibility.

The collector fetches only fixed allowlisted HTTPS hosts with certificate checks,
no proxies, no redirects and no credentials. Agent/model text cannot choose a URL,
command or policy. The gateway's new `conferences.opportunities.read` capability
reads only an operator-configured snapshot; it accepts no arguments. Snapshot size
and age are bounded. The model selects only candidate IDs, with bounded suggestion
text. Its suggestions never replace deterministic source URLs or deadlines.

## Private profile and retained opportunities

`~/.config/herd/cricket/profile.json` is editable and private. The initial profile
contains only the owner's stated topics and public writing links, with unspecified
geography, travel budget and availability. It does not claim comprehensive biography,
automatic style learning or continuous publication indexing. Initialize once:

```bash
python3 run/cricket.py init-profile
```

State under `~/.local/state/herd-runtime/cricket/` includes the current evidence
snapshot, last research receipt and SQLite opportunity/outbox records. A daily
completed-run key avoids repeated model calls. Opportunity ID and verified closing
instant deduplicate notices; retrieval timestamps do not create new opportunities.
A primary deadline change suppresses an old queued notice pending fresh research.
Closed opportunities cannot be delivered. A successful send is recorded before
the next notice; a lost Telegram response or local receipt can still cause a
duplicate. Exactly-once delivery is not claimed. A failed daily run produces a
daytime failure alert, rather than a false "no opportunities" result.

```bash
python3 run/cricket.py status
python3 run/cricket.py dismiss --id OPPORTUNITY_ID
```

Dismissals persist across future research. In-group conversational dismissal is
not implemented. Remove the private profile and state only when intentionally
resetting Cricket; doing so removes deduplication and historical decisions.

## Local activation

Run the complete gate, independent review and container qualification before
promoting the candidate. Back up the current private runtime config, catalog,
launch settings and Aspire service configuration. Preserve peer grants, volumes,
the existing inference endpoint and the gateway's exclusive state directory.

Add Cricket as an explicit baseline principal with an unused dedicated UID from
62100–62115. Its exact sole grant is
`conferences.opportunities.read / bastion / conferences`. The built-in optional
console is on port 17645; refuse activation if this identity/port is already used.
Set `conferenceOpportunitiesFile` to the absolute private `snapshot.json` path and
point `agentsDirectory` at the matching source definitions. Do not copy the
Telegram token into runtime grants, manifests, the snapshot or containers.

Build the matching candidate image/gateway with `./run/build_containers.sh` and
activate only the local Herd Aspire application while idle. Keep a versioned
image tag and the previous service working directory for rollback. New Cricket
uses the preallocated private container slot; existing animal volumes remain.

Install `run/cricket.py` and the matching `run/telegram_notifications.py` in
`~/.local/share/herd/cricket/`, mode 0700. Install the four `herd-cricket-*` unit
templates under `~/.config/systemd/user/`, then:

```bash
systemctl --user daemon-reload
systemctl --user enable --now herd-cricket-research.timer herd-cricket-notify.timer
```

Check both next calendar instants, all five agent readiness endpoints and the
gateway. A bounded first research run is a real-model operation, separate from
synthetic tests:

```bash
python3 run/cricket.py research
```

It performs at most one bounded Cricket assessment through the existing shared
gateway when verified candidates exist. `notify` sends real messages to the paired
group only within daytime hours. A timer listing proves scheduling, not successful
research, Telegram delivery or phone receipt. Retain revision-bound private
qualification evidence and distinguish these outcomes.

To stop the mission, disable both Cricket timers. To roll back its runtime,
restore the backed-up private config and Aspire working directory/image while idle,
then restart only Herd. Preserve peer state and the inference service.
