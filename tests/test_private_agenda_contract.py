"""Consumer contract tests for Herd #66. Network fixtures bind to loopback only."""

from contextlib import closing, contextmanager
import datetime as dt
from dataclasses import replace
import http.server
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from private_agenda_contract_fixture import (
    AgendaContractClient, CHILD, ENTRY, EXCLUDED, EXTRA_CHILD, SELECTED_LABEL, VERSION,
    VersionedAgendaProvider,
)
from test_domusmind_agenda import DomusMindAgendaFixture, McpSource, uds
from test_private_shepherd_pilot import (
    QUESTION, PrivatePilotExperiment, SimulatedLocalModel, SimulatedTelegram, Update,
)


@contextmanager
def open_pilot(path, client, model, transport):
    with closing(sqlite3.connect(path)) as state:
        yield PrivatePilotExperiment(state, client, model, transport)


class PrivateAgendaContract(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "agenda-pilot.sqlite"
        self.provider = VersionedAgendaProvider()
        self.model = SimulatedLocalModel()
        self.transport = SimulatedTelegram()
        self.update = Update()
        self.before_delivery = lambda: None
        self.change_response = lambda request, response: response
        self.client = AgendaContractClient(self.exchange, lambda: self.provider.now)

    def exchange(self, raw):
        request = json.loads(raw)
        if request["action"] == "authorize-delivery":
            self.before_delivery()
        return json.dumps(self.change_response(request, json.loads(self.provider.exchange(raw))))

    def open(self):
        return open_pilot(self.path, self.client, self.model, self.transport)

    def test_selected_scope_and_household_day_survive_restart_as_metadata_only(self):
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "acknowledged")
            self.assertEqual(pilot.state.execute("SELECT * FROM updates").fetchall(), [(72, "acknowledged")])
            self.assertEqual(pilot.outcomes, ["sending", "acknowledged"])
        self.assertEqual(self.transport.sent, [(
            self.update.chat,
            f"Shepherd · DomusMind Agenda\n2026-12-15 (Europe/Madrid)\n{SELECTED_LABEL} · 09:00 · {ENTRY}",
        )])
        self.assertEqual(self.model.questions, [QUESTION])
        resolve, read, delivery = self.provider.requests
        self.assertEqual([x["action"] for x in (resolve, read, delivery)], ["resolve", "read", "authorize-delivery"])
        self.assertEqual([x["version"] for x in (resolve, read, delivery)], [VERSION] * 3)
        self.assertEqual(resolve["attempt"], read["attempt"])
        self.assertEqual(read["scope"], delivery["scope"])
        self.assertEqual(delivery["attempt"], read["attempt"])
        self.assertEqual(read["scope"]["children"], [CHILD])
        self.assertEqual(read["day"], "today")
        self.assertNotIn(QUESTION, json.dumps(self.provider.requests))
        self.assertEqual(self.provider.results, {})
        with self.open() as pilot:
            self.assertEqual(pilot.next_offset(), 73)
            self.assertEqual(pilot.receive(self.update), "duplicate")
        self.assertEqual(len(self.provider.requests), 3)
        for value in (QUESTION, ENTRY, EXCLUDED, SELECTED_LABEL, CHILD, delivery["reference"]):
            self.assertNotIn(value.encode(), self.path.read_bytes())

    def test_one_paired_bot_and_one_original_adult_destination(self):
        with self.open() as pilot:
            self.assertEqual(pilot.receive(replace(self.update, bot="family-group-bot")), "ignored")
            self.assertEqual(pilot.receive(replace(self.update, private=False)), "ignored")
            self.assertEqual(pilot.receive(replace(self.update, number=73, original=False)), "ignored")
            self.assertEqual(pilot.receive(replace(self.update, number=74, bot_sender=True)), "ignored")
            self.assertEqual(pilot.receive(replace(self.update, number=75, sender=99)), "denied")
            self.assertEqual(pilot.receive(replace(self.update, number=76, chat=99)), "denied")
            self.provider.active_adult = False
            self.assertEqual(pilot.receive(replace(self.update, number=77)), "denied")
        self.assertEqual([r["action"] for r in self.provider.requests], ["resolve"] * 3)
        self.assertEqual(self.model.questions, [])
        self.assertEqual(self.transport.sent, [])

    def test_empty_requires_fresh_authorization_and_has_attribution(self):
        self.provider.read_status = "empty"
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "empty")
        self.assertEqual(self.provider.requests[-1]["action"], "authorize-delivery")
        self.assertEqual(self.transport.sent, [(
            self.update.chat, "Shepherd · DomusMind Agenda\n2026-12-15 (Europe/Madrid)\nNo authorized entries.",
        )])

    def test_denied_unavailable_and_incomplete_reads_are_distinct(self):
        with self.open() as pilot:
            for number, status in enumerate(("denied", "unavailable", "incomplete"), start=72):
                with self.subTest(status=status):
                    self.provider.read_status = status
                    self.assertEqual(pilot.receive(replace(self.update, number=number)), status)
        self.assertEqual([r["action"] for r in self.provider.requests], ["resolve", "read"] * 3)
        self.assertEqual(self.transport.sent, [])

    def test_unknown_household_zone_denies_read(self):
        self.provider.zone = "Fixture/Unknown"
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "denied")
        self.assertEqual(self.provider.results, {})
        self.assertEqual(self.transport.sent, [])

    def test_scope_narrowing_after_read_withholds_whole_reply(self):
        self.provider.children.append(EXTRA_CHILD)
        self.before_delivery = lambda: self.provider.children.remove(EXTRA_CHILD)
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        self.assertEqual(self.provider.requests[-1]["scope"]["children"], [CHILD, EXTRA_CHILD])
        self.assertEqual(self.transport.sent, [])

    def test_grant_revocation_after_read_blocks_reply_and_restart(self):
        self.before_delivery = lambda: setattr(self.provider, "active_grant", False)
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "duplicate")
        self.assertEqual([r["action"] for r in self.provider.requests], ["resolve", "read", "authorize-delivery"])
        self.assertEqual(self.transport.sent, [])

    def test_destination_change_after_read_blocks_reply(self):
        self.before_delivery = lambda: self.provider.target.update(chat=99)
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        self.assertEqual(self.transport.sent, [])

    def test_mismatched_destination_in_authorization_response_is_rejected(self):
        def wrong_destination(request, response):
            if request["action"] == "authorize-delivery":
                response["destination"]["chat"] = 99
            return response

        self.change_response = wrong_destination
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        self.assertEqual(self.transport.sent, [])

    def test_authorization_timeout_after_server_decision_withholds_reply(self):
        def lose_decision(request, response):
            if request["action"] == "authorize-delivery":
                raise TimeoutError
            return response

        self.change_response = lose_decision
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        self.assertEqual(self.provider.results, {})
        self.assertEqual(self.transport.sent, [])

    def test_expired_result_cannot_be_authorized(self):
        self.before_delivery = lambda: setattr(self.provider, "now", self.provider.now + dt.timedelta(seconds=31))
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        self.assertEqual(self.transport.sent, [])

    def test_expired_delivery_decision_cannot_be_used(self):
        def delay_decision(request, response):
            if request["action"] == "authorize-delivery":
                self.provider.now += dt.timedelta(seconds=6)
            return response

        self.change_response = delay_decision
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        self.assertEqual(self.provider.results, {})
        self.assertEqual(self.transport.sent, [])

    def test_new_grant_revision_cannot_authorize_old_projection(self):
        self.before_delivery = lambda: setattr(self.provider, "grant_revision", 2)
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        self.assertEqual(self.transport.sent, [])

    def test_projection_revision_change_withholds_reply(self):
        self.before_delivery = lambda: setattr(self.provider, "data_revision", 2)
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "withheld")
        self.assertEqual(self.transport.sent, [])

    def test_result_reference_and_decision_are_bound_to_one_attempt(self):
        scope = self.client.admit(self.update, "first-attempt")
        alternate = self.client.admit(self.update, "another-attempt")
        projection = self.client.read(self.update, "first-attempt", scope, "today").projection
        self.assertIsNotNone(projection)
        self.assertFalse(self.client.delivery_allows(self.update, "another-attempt", alternate, projection))
        self.assertTrue(self.client.delivery_allows(self.update, "first-attempt", scope, projection))
        self.assertFalse(self.client.delivery_allows(self.update, "first-attempt", scope, projection))
        self.assertEqual(self.client.read(self.update, "first-attempt", scope, "today").status, "denied")

    def test_unknown_contract_version_stops_before_read(self):
        self.change_response = lambda request, response: {**response, "version": "unknown"}
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "unavailable")
        self.assertEqual([r["action"] for r in self.provider.requests], ["resolve"])
        self.assertEqual(self.transport.sent, [])

    def test_uncertain_acknowledgment_survives_restart_without_new_attempt(self):
        self.transport.acknowledges = False
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "uncertain")
        with self.open() as pilot:
            self.assertEqual(pilot.receive(self.update), "duplicate")
            self.assertEqual(pilot.state.execute("SELECT outcome FROM updates").fetchone(), ("uncertain",))
        self.assertEqual(len(self.transport.sent), 1)
        self.assertEqual([r["action"] for r in self.provider.requests], ["resolve", "read", "authorize-delivery"])


class StrictDayMcpSource(McpSource):
    """Existing MCP wire shape backed by the same synthetic Agenda data."""

    def tool_result(self, params):
        provider = self.server.provider
        if params["name"] == "household_members_list":
            members = [{"memberId": member["id"], "name": member["label"], "role": "Child"}
                       for member in provider.project("")["members"]]
            return {"content": [], "structuredContent": {
                "members": members, "householdTimeZone": provider.zone, "timeZoneAuthority": "domusmind:household-settings",
            }}
        if params["name"] != "agenda_get":
            return super().tool_result(params)
        day = params["arguments"]["from"]
        if day != params["arguments"]["to"]:
            return {"isError": True, "content": [], "structuredContent": {"code": "FIXTURE_ONE_DAY_REQUIRED"}}
        zone = ZoneInfo(provider.zone)
        agendas = []
        for member in provider.project(day)["members"]:
            events = []
            for entry in member["entries"]:
                local_start = dt.datetime.fromisoformat(f'{day}T{entry["localTime"]}').replace(tzinfo=zone)
                utc_start = local_start.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
                events.append({"title": entry["title"], "startsAtUtc": utc_start,
                               "endsAtUtc": None, "allDay": False, "status": "scheduled"})
            agendas.append({"memberId": member["id"], "memberName": member["label"], "events": events})
        return {"content": [], "structuredContent": {"events": [], "listItems": [], "notes": [], "memberAgendas": agendas}}


class CaptureOtlp(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        payload = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.captured.append((self.path, payload))
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()


class PrivateAgendaTransport(DomusMindAgendaFixture, unittest.TestCase):
    source_handler = StrictDayMcpSource
    household_zone = "Etc/UTC"

    def setUp(self):
        self.provider = VersionedAgendaProvider(zone=self.household_zone)
        self.otel = http.server.ThreadingHTTPServer(("127.0.0.1", 0), CaptureOtlp)
        self.otel.captured = []
        threading.Thread(target=self.otel.serve_forever, daemon=True).start()
        self.addCleanup(self.otel.server_close)
        self.addCleanup(self.otel.shutdown)
        address = f"http://127.0.0.1:{self.otel.server_port}"
        env = {"HERD_OTLP_LOGS": "1", "OTEL_BSP_SCHEDULE_DELAY": "100", "OTEL_BLRP_SCHEDULE_DELAY": "100",
               "OTEL_METRIC_EXPORT_INTERVAL": "100", "OTEL_EXPORTER_OTLP_ENDPOINT": address,
               "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf", "OTEL_EXPORTER_OTLP_HEADERS": ""}
        for signal in ("TRACES", "METRICS", "LOGS"):
            env[f"OTEL_EXPORTER_OTLP_{signal}_ENDPOINT"] = f"{address}/v1/{signal.lower()}"
            env[f"OTEL_EXPORTER_OTLP_{signal}_PROTOCOL"] = "http/protobuf"
            env[f"OTEL_EXPORTER_OTLP_{signal}_HEADERS"] = ""
        with patch.dict("os.environ", env):
            super().setUp()

    def configure_gateway(self):
        self.source.provider = self.provider
        self.config["pack"] = {"enabled": True, "firstResponder": "shepherd", "grants": []}
        pack = self.f.dir / "control" / "pack-conversations.json"
        pack.write_text(json.dumps({"version": 1, "threads": [{
            "id": "fixture-thread", "title": "Unrelated synthetic Pack history", "created": "2026-12-14T12:00:00Z",
            "contextStart": 0, "messages": [],
        }]}))
        pack.chmod(0o600)

    def gateway_projection(self, day):
        result = self.call(self.caps[1], {"when": day})
        self.last_gateway_result = result
        if result["status"] != "Executed":
            return None
        agenda = result["data"]
        members = [
            {"id": member["memberId"], "label": member["name"], "entries": [
                {"title": event["title"], "localTime": dt.datetime.fromisoformat(event["startsAt"]).strftime("%H:%M")}
                for event in member["events"]
            ]}
            for member in agenda["members"]
        ]
        return {"date": agenda["date"], "zone": agenda["timeZone"],
                "source": "DomusMind", "truncated": False, "members": members}

    def test_one_day_through_existing_tls_mcp_keeps_payload_out_of_pack_and_otlp(self):
        self.provider.read_projection = self.gateway_projection
        client = AgendaContractClient(self.provider.exchange, lambda: self.provider.now)
        transport = SimulatedTelegram()
        self.assertTrue(json.loads(uds(self.f.socket, "/pack/status")[1])["enabled"])
        pack = self.f.dir / "control" / "pack-conversations.json"
        initial_pack = pack.read_bytes()
        checkpoint = self.f.dir / "pilot.sqlite"
        with open_pilot(checkpoint, client, SimulatedLocalModel(), transport) as pilot:
            self.assertEqual(pilot.receive(Update()), "acknowledged")
        self.assertEqual(self.source.calls[-1]["arguments"], {"from": "2026-12-14", "to": "2026-12-14"})
        self.assertEqual([r["name"] for r in self.source.calls], ["household_members_list", "agenda_get"])
        self.assertEqual({path for _, path in self.source.paths}, {"/mcp"})
        self.assertEqual(transport.sent, [(
            Update().chat, f"Shepherd · DomusMind Agenda\n2026-12-14 (Etc/UTC)\n{SELECTED_LABEL} · 09:00 · {ENTRY}",
        )])
        self.assertEqual(pack.read_bytes(), initial_pack)
        self.assertEqual(len(self.provider.requests), 3)
        execution = self.last["executionId"].encode()
        snapshot_status, snapshot = uds(self.f.socket, "/telemetry")
        self.assertEqual(snapshot_status, 200)
        self.assertIn(self.last["executionId"], snapshot)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            correlated = {path for path, raw in self.otel.captured if execution in raw}
            if {"/v1/traces", "/v1/logs"} <= correlated and any(
                path == "/v1/metrics" and b"Herd.Platform" in raw for path, raw in self.otel.captured
            ):
                break
            time.sleep(.025)
        else:
            self.fail("Expected correlated capability trace and audit log plus Herd metrics")
        self.f.process.terminate()
        self.f.process.wait(8)
        self.f.log.seek(0)
        observed = [snapshot.encode(), self.f.log.read().encode(), checkpoint.read_bytes(),
                    *(raw for _, raw in self.otel.captured),
                    *(file.read_bytes() for file in (self.f.dir / "control").rglob("*") if file.is_file())]
        reference = self.provider.requests[-1]["reference"]
        for value in (QUESTION, SELECTED_LABEL, ENTRY, EXCLUDED, CHILD, reference, self.source.token):
            with self.subTest(marker=value):
                self.assertFalse(any(value.encode() in payload for payload in observed))

    def test_madrid_transport_requests_and_returns_one_household_local_day(self):
        self.provider.zone = self.source.zone = self.connection["householdTimeZone"] = "Europe/Madrid"
        self.restart()
        self.provider.read_projection = self.gateway_projection
        client = AgendaContractClient(self.provider.exchange, lambda: self.provider.now)
        transport = SimulatedTelegram()
        with open_pilot(self.f.dir / "pilot.sqlite", client, SimulatedLocalModel(), transport) as pilot:
            self.assertEqual(pilot.receive(Update()), "acknowledged")
        self.assertEqual(self.source.calls[-1]["arguments"], {"from": "2026-12-15", "to": "2026-12-15"})
        projected = self.last_gateway_result["data"]["members"][0]["events"]
        self.assertEqual([ENTRY], [event["title"] for event in projected])
        self.assertEqual("2026-12-15T09:00:00+01:00", projected[0]["startsAt"])
        self.assertEqual([request["action"] for request in self.provider.requests],
                         ["resolve", "read", "authorize-delivery"])
        self.assertEqual(transport.sent, [(
            Update().chat, f"Shepherd · DomusMind Agenda\n2026-12-15 (Europe/Madrid)\n{SELECTED_LABEL} · 09:00 · {ENTRY}",
        )])
