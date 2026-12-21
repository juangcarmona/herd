"""Test-only DomusMind protocol. Operation names and JSON fields are fixture vocabulary."""

import datetime as dt
import json
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from test_domusmind_agenda import CHILD, OTHER
from test_private_shepherd_pilot import Projection, ReadResult, Update

VERSION = "herd-private-agenda-fixture/1"
SERVICE = "fixture-named-shepherd"
OPERATION = "mcp.agenda.read"
BINDING = "fixture-private-binding"
EXTRA_CHILD = "44444444-4444-4444-8444-444444444444"
SELECTED_LABEL = "SYNTHETIC_SELECTED_CHILD"
ENTRY = "SYNTHETIC_SELECTED_AGENDA_TITLE"
EXCLUDED = "SYNTHETIC_EXCLUDED_AGENDA_TITLE"
NOW = dt.datetime(2026, 12, 14, 23, 45, tzinfo=dt.timezone.utc)


def destination(update):
    return {"bot": update.bot, "sender": update.sender, "chat": update.chat}


class VersionedAgendaProvider:
    """Pre-linked synthetic adult, explicit grant and in-memory result authority."""

    def __init__(self, *, zone="Europe/Madrid", now=NOW):
        self.target = destination(Update())
        self.zone = zone
        self.now = now
        self.children = [CHILD]
        self.active_adult = True
        self.active_link = True
        self.active_grant = True
        self.destination_allowed = True
        self.grant_revision = 1
        self.data_revision = 1
        self.read_status = "ok"
        self.requests = []
        self.attempts = {}
        self.read_attempts = set()
        self.results = {}
        self.read_projection = self.project

    def link_allows(self, request):
        return self.active_adult and self.active_link and request["destination"] == self.target

    def scope_allows(self, request):
        return self.link_allows(request) and self.active_grant and self.destination_allowed

    def exchange(self, raw):
        request = json.loads(raw)
        self.requests.append(request)
        dispatch = {
            "link-status": self.link_status,
            "resolve": self.resolve,
            "read": self.read,
            "authorize-delivery": self.authorize_delivery,
        }
        if (request["version"], request["service"], request["operation"]) != (VERSION, SERVICE, OPERATION):
            return json.dumps({"version": VERSION, "status": "denied"})
        return json.dumps({"version": VERSION, **dispatch[request["action"]](request)})

    def link_status(self, request):
        return {"status": "linked" if self.link_allows(request) else "denied"}

    def resolve(self, request):
        if not self.scope_allows(request) or not self.children or request["attempt"] in self.attempts:
            return {"status": "denied"}
        scope = {"attempt": request["attempt"], "binding": BINDING,
                 "destination": request["destination"], "children": list(self.children),
                 "grantRevision": self.grant_revision}
        self.attempts[scope["attempt"]] = scope
        return {"status": "allowed", "scope": scope}

    def current_scope(self, request):
        return (self.scope_allows(request)
                and request["scope"] == self.attempts.get(request["attempt"])
                and request["scope"]["children"] == self.children
                and request["scope"]["grantRevision"] == self.grant_revision
                and request["scope"]["destination"] == request["destination"])

    def read(self, request):
        attempt = request["attempt"]
        if (not self.current_scope(request) or attempt in self.read_attempts
                or request["day"] not in ("today", "tomorrow")):
            return {"status": "denied"}
        self.read_attempts.add(attempt)
        if self.read_status in ("denied", "unavailable", "incomplete"):
            return {"status": self.read_status}
        try:
            local_day = self.now.astimezone(ZoneInfo(self.zone)).date()
        except (ValueError, ZoneInfoNotFoundError):
            return {"status": "denied"}
        if request["day"] == "tomorrow":
            local_day += dt.timedelta(days=1)
        projection = self.read_projection(local_day.isoformat())
        if projection is None:
            return {"status": "unavailable"}
        reference = f"synthetic-result-{uuid.uuid4().hex}"
        self.results[reference] = {
            "scope": request["scope"], "revision": self.data_revision,
            "projection": projection, "expires": self.now + dt.timedelta(seconds=30),
        }
        status = "ok" if any(member["entries"] for member in projection["members"]) else "empty"
        return {"status": status, "reference": reference, "projection": projection}

    def project(self, day):
        directory = {
            CHILD: (SELECTED_LABEL, [{"title": ENTRY, "localTime": "09:00"}]),
            EXTRA_CHILD: ("SYNTHETIC_EXTRA_CHILD", []),
            OTHER: ("SYNTHETIC_EXCLUDED_CHILD", [{"title": EXCLUDED, "localTime": "10:00"}]),
        }
        members = []
        for child in self.children:
            name, entries = directory[child]
            members.append({"id": child, "label": name, "entries": [] if self.read_status == "empty" else entries})
        return {"date": day, "zone": self.zone, "source": "DomusMind", "truncated": False, "members": members}

    def authorize_delivery(self, request):
        result = self.results.get(request["reference"])
        if (not self.current_scope(request) or result is None or result["expires"] <= self.now
                or result["scope"] != request["scope"] or result["revision"] != self.data_revision):
            return {"status": "denied"}
        del self.results[request["reference"]]
        return {
            "status": "allowed", "operation": OPERATION, "destination": request["destination"],
            "scope": request["scope"], "reference": request["reference"],
            "expires": min(result["expires"], self.now + dt.timedelta(seconds=5)).isoformat(),
        }


class AgendaContractClient:
    def __init__(self, exchange, clock):
        self.exchange = exchange
        self.clock = clock

    def call(self, action, update, **details):
        request = {"version": VERSION, "action": action, "service": SERVICE,
                   "operation": OPERATION, "destination": destination(update), **details}
        response = json.loads(self.exchange(json.dumps(request)))
        if response.get("version") != VERSION:
            raise TimeoutError("Unsupported synthetic contract version")
        return response

    def admit(self, update, attempt):
        response = self.call("resolve", update, attempt=attempt)
        scope = response.get("scope")
        if (response["status"] == "allowed" and scope and scope["attempt"] == attempt
                and scope["destination"] == destination(update) and scope["children"]):
            return scope
        return None

    def link_allows(self, update):
        return self.call("link-status", update)["status"] == "linked"

    def read(self, update, attempt, admission, day):
        response = self.call("read", update, attempt=attempt, scope=admission, day=day)
        status = response["status"]
        if status not in ("ok", "empty"):
            return ReadResult(status)
        projection = response["projection"]
        if projection["truncated"]:
            return ReadResult("incomplete")
        if ([member["id"] for member in projection["members"]] != admission["children"]
                or projection["source"] != "DomusMind"):
            return ReadResult("denied")
        lines = [f'{projection["date"]} ({projection["zone"]})']
        entries = [
            f'{member["label"]} · {entry["localTime"]} · {entry["title"]}'
            for member in projection["members"] for entry in member["entries"]
        ]
        if (status == "empty") != (not entries):
            return ReadResult("unavailable")
        lines.extend(entries or ["No authorized entries."])
        return ReadResult(status, Projection(response["reference"], "\n".join(lines)))

    def delivery_allows(self, update, attempt, admission, projection):
        response = self.call("authorize-delivery", update, attempt=attempt,
                             scope=admission, reference=projection.reference)
        return (response["status"] == "allowed" and response["operation"] == OPERATION
                and response["scope"] == admission and response["reference"] == projection.reference
                and response["destination"] == destination(update)
                and dt.datetime.fromisoformat(response["expires"]) > self.clock())
