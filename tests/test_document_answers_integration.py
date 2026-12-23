"""Document answer admission, extraction and privacy over the real TLS listener."""

import argparse
from contextlib import closing
from copy import deepcopy
import datetime as dt
import http.client
import http.server
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid
from unittest.mock import patch

from local_tls_fixture import create_local_pki, fingerprint, loopback_port
from test_family_channel_integration import SelectionModel
from test_process_integration import DOTNET, ROOT, Fixture, uds

CONTRACT = json.loads((ROOT / "tests/fixtures/herd-document-answers-v1.json").read_text())
GROUP_CONTRACT = json.loads((ROOT / "tests/fixtures/herd-document-answers-telegram-group-v1.json").read_text())
INTENT_CONTRACT = json.loads((ROOT / "tests/fixtures/herd-family-intent-v0.1.json").read_text())
SHOPPING_CONTRACT = json.loads((ROOT / "tests/fixtures/shopping-workflow-contract.json").read_text())
ROUTE = CONTRACT["endpoint"]
INTENT_ROUTE = INTENT_CONTRACT["endpoint"]
REQUEST = CONTRACT["request"]
MODEL = CONTRACT["answered"]["model"]
GATEWAY = ROOT / "src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll"


class DocumentAnswersIntegration(unittest.TestCase):
    real_model = False
    consumer = None

    def setUp(self):
        self.pki = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="herd-doc-test-", dir="/tmp")))
        create_local_pki(self.pki, ["domusmind", "other"])
        self.port = loopback_port()
        self.policy = self.pki / "policy.json"
        self.grant = {"certificateSha256": fingerprint(self.pki / "domusmind.pem"),
                      "householdId": REQUEST["householdId"], "audience": deepcopy(REQUEST["audience"]),
                      "purpose": "document-answer"}
        self.set_policy([self.grant])
        self.model = None
        if not self.real_model:
            self.model = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SelectionModel)
            self.model.requests = []
            self.model.entered = threading.Event()
            self.model.release = threading.Event()
            self.model.release.set()
            self.model.status = 200
            self.model.selection = json.dumps({"quotes": CONTRACT["answered"]["quotes"]})
            self.model.model_override = None
            threading.Thread(target=self.model.serve_forever, daemon=True).start()
            self.addCleanup(self.model.server_close)
            self.addCleanup(self.model.shutdown)

        def configure(config, *_):
            port = self.model.server_port if self.model is not None else 12415
            config["inferenceProfiles"]["local"].update(endpoint=f"http://127.0.0.1:{port}/v1", model=MODEL, timeoutSeconds=12)
            config["documentAnswers"] = {
                "listenAddress": "127.0.0.1", "port": self.port,
                "certificateFile": str(self.pki / "server.pem"), "privateKeyFile": str(self.pki / "server.key"),
                "trustCertificateFile": str(self.pki / "ca.pem"), "policyFile": str(self.policy),
                "enableSynopsis": getattr(self, "enable_synopsis", False),
            }
            config["pack"] = {"enabled": True, "firstResponder": "shepherd", "grants": []}

        clean = {key: value for key, value in os.environ.items()
                 if not key.startswith("OTEL_") and key not in {"HERD_OPERATOR_HOST", "HERD_AGENT_CATALOG",
                                                                 "HERD_ALLOW_APPLY", "HERD_OTLP_LOGS", "TMPDIR"}}
        with patch.dict(os.environ, clean, clear=True):
            self.gateway = Fixture(identity="shepherd", real=True, configure=configure)
        self.addCleanup(self.gateway.close)

    def set_policy(self, grants):
        pending = self.policy.with_suffix(".tmp")
        pending.write_text(json.dumps({"grants": grants}))
        pending.chmod(0o600)
        pending.replace(self.policy)

    def request(self, **overrides):
        now = dt.datetime.now(dt.timezone.utc)
        return {**deepcopy(REQUEST), "requestId": str(uuid.uuid4()), "issuedAtUtc": now.isoformat(),
                "expiresAtUtc": (now + dt.timedelta(seconds=45)).isoformat(), **overrides}

    def tls(self, certificate="domusmind"):
        context = ssl.create_default_context(cafile=str(self.pki / "ca.pem"))
        if certificate:
            context.load_cert_chain(str(self.pki / f"{certificate}.pem"), str(self.pki / f"{certificate}.key"))
        return http.client.HTTPSConnection("127.0.0.1", self.port, context=context, timeout=16)

    def send(self, body, path=ROUTE):
        with closing(self.tls()) as connection:
            connection.request("POST", path, body if isinstance(body, bytes) else json.dumps(body),
                               {"Content-Type": "application/json"})
            response = connection.getresponse()
            self.assertEqual("no-store", response.getheader("Cache-Control"))
            return response.status, json.loads(response.read())

    def restart(self):
        self.gateway.process.terminate()
        self.gateway.process.wait(8)
        self.gateway.process = subprocess.Popen([DOTNET, str(GATEWAY)], env=self.gateway.env,
                                               stdout=self.gateway.log, stderr=subprocess.STDOUT)
        for _ in range(120):
            if self.gateway.process.poll() is not None:
                break
            try:
                if uds(self.gateway.socket, "/health/live")[0] == 200:
                    return
            except (OSError, http.client.HTTPException):
                pass
            time.sleep(.05)
        self.fail("Gateway did not restart")

    def enable_intent(self):
        path = Path(self.gateway.env["HERD_RUNTIME_CONFIG"])
        config = json.loads(path.read_text())
        config["documentAnswers"]["enableIntentPlanning"] = True
        path.write_text(json.dumps(config))
        fixture = INTENT_CONTRACT["request"]
        self.set_policy([self.grant, {**self.grant, "householdId": fixture["householdId"], "audience": fixture["audience"]}])
        self.restart()

    def intent_request(self, **overrides):
        now = dt.datetime.now(dt.timezone.utc)
        return {**deepcopy(INTENT_CONTRACT["request"]), "turnId": str(uuid.uuid4()), "issuedAtUtc": now.isoformat(),
                "expiresAtUtc": (now + dt.timedelta(seconds=45)).isoformat(), **overrides}

    def test_family_intent_is_disabled_by_default(self):
        self.assertEqual((404, {"code": "not-found"}), self.send(self.intent_request(), INTENT_ROUTE))
        self.assertEqual([], self.model.requests)

    def test_family_intent_mtls_returns_the_golden_proposals_and_typed_outcomes(self):
        self.enable_intent()
        cases = (
            ("agendaProposed", INTENT_CONTRACT["request"]["text"], INTENT_CONTRACT["agendaProposed"]["proposal"]),
            ("shoppingProposed", "CVrea una lsita de la comrpa para navbidad", INTENT_CONTRACT["shoppingProposed"]["proposal"]),
            ("clarify", "añade que hoy tengo ensayo a las8", {"kind": "clarify", "arguments": INTENT_CONTRACT["clarify"]["clarification"]}),
            ("clarify", "añade que hoy tengo ensayo a las8", INTENT_CONTRACT["agendaProposed"]["proposal"]),
            ("clarify", "añade que hoy tengo ensayo a las8", {"kind": "clarify", "arguments": {"reason": "ambiguous_time"}}),
            ("unsupported", "enciende la luz", {"kind": "unsupported", "arguments": {}}),
            ("unavailable", "añádeme ensayo hoy a las 20:00", None),
        )
        for outcome, text, completion in cases:
            with self.subTest(outcome=outcome):
                request = self.intent_request(text=text)
                if completion is None:
                    self.model.status = 503
                else:
                    self.model.selection = json.dumps(completion)
                expected = {**INTENT_CONTRACT[outcome], "turnId": request["turnId"]}
                self.assertEqual((200, expected), self.send(request, INTENT_ROUTE))
                model_request = self.model.requests[-1]
                self.assertEqual(text, model_request["messages"][1]["content"])
                self.assertNotIn("tools", model_request)
                self.assertNotIn("tool_choice", model_request)
                for marker in (request["turnId"], request["householdId"], request["audience"]["id"]):
                    self.assertNotIn(marker, json.dumps(model_request))

        self.assertEqual(len(cases), len(self.model.requests))
        control = self.gateway.dir / "control"
        persisted = b"\n".join(path.read_bytes() for path in control.glob("*") if path.is_file())
        self.gateway.log.seek(0)
        persisted += self.gateway.log.read().encode()
        for _, text, _ in cases:
            self.assertNotIn(text.encode(), persisted)
        self.assertNotIn(b"Navidad", persisted)
        self.assertFalse((control / "pack-conversations.json").exists())

    def test_family_intent_requires_the_exact_group_grant_and_strict_envelope(self):
        self.enable_intent()
        request = self.intent_request()
        for overrides in ({"householdId": str(uuid.uuid4())},
                          {"audience": {"kind": "telegram-group", "id": str(uuid.uuid4())}}):
            self.assertEqual((403, {"code": "scope-denied"}), self.send({**request, **overrides}, INTENT_ROUTE))
        for overrides in ({"actorId": str(uuid.uuid4())}, {"allowedIntents": ["property.list"]},
                          {"allowedIntents": ["agenda.create", "agenda.create"]},
                          {"audience": {"kind": "personal", "id": request["audience"]["id"]}},
                          {"expiresAtUtc": "2026-01-01T00:00:00Z"}):
            self.assertEqual((400, {"code": "invalid-request"}), self.send({**request, **overrides}, INTENT_ROUTE))
        for certificate in (None, "other"):
            # The server may finish rejecting TLS while the client is still doing I/O.
            with (
                closing(self.tls(certificate)) as connection,
                self.assertRaises((ssl.SSLError, http.client.RemoteDisconnected, BrokenPipeError)),
            ):
                connection.request("POST", INTENT_ROUTE, json.dumps(request), {"Content-Type": "application/json"})
                connection.getresponse()
        self.assertEqual((413, {"code": "request-too-large"}), self.send(b"x" * 8193, INTENT_ROUTE))
        self.assertEqual([], self.model.requests)

    def test_shopping_intent_golden_http_contract_preserves_typed_batches_and_context(self):
        self.enable_intent()
        cases = SHOPPING_CONTRACT["examples"]
        for name, fixture in cases.items():
            with self.subTest(case=name):
                overrides = {key: value for key, value in fixture["request"].items()
                             if key not in ("turnId", "issuedAtUtc", "expiresAtUtc")}
                request = self.intent_request(**overrides)
                expected = {**fixture["result"], "turnId": request["turnId"]}
                model = expected["proposal"] or {"kind": "clarify", "arguments": expected["clarification"]}
                if name == "addWithoutList":
                    model = {"kind": "shopping.add", "arguments": {"items": [{"name": "leche"}, {"name": "turrón"}]}}
                self.model.selection = json.dumps(model)
                self.assertEqual((200, expected), self.send(request, INTENT_ROUTE))
                self.assertNotIn("tools", self.model.requests[-1])
                for private in (request["turnId"], request["audience"]["id"], request["householdId"]):
                    self.assertNotIn(private, json.dumps(self.model.requests[-1]))
        self.assertEqual(len(cases), len(self.model.requests))

    def test_shopping_intent_rejects_context_on_legacy_requests_and_unadmitted_kinds(self):
        self.enable_intent()
        for overrides in ({"allowedIntents": ["shopping.add"]}, {"hasCurrentShoppingList": True},
                          {"hasCurrentShoppingList": False}, {"hasCurrentShoppingList": None},
                          {"protocol": SHOPPING_CONTRACT["protocol"], "hasCurrentShoppingList": None}):
            self.assertEqual((400, {"code": "invalid-request"}),
                             self.send(self.intent_request(**overrides), INTENT_ROUTE))
        self.assertEqual([], self.model.requests)
        self.model.selection = json.dumps(SHOPPING_CONTRACT["examples"]["purchase"]["result"]["proposal"])
        for protocol in (INTENT_CONTRACT["protocol"], SHOPPING_CONTRACT["protocol"]):
            request = self.intent_request(protocol=protocol, allowedIntents=["shopping.create"])
            expected = {**INTENT_CONTRACT["unavailable"], "protocol": protocol, "turnId": request["turnId"],
                        "code": "invalid_model_reply"}
            self.assertEqual((200, expected), self.send(request, INTENT_ROUTE))
            self.assertNotIn("shopping.purchase", self.model.requests[-1]["messages"][0]["content"])

    def test_shopping_intent_withholds_invalid_model_arguments(self):
        self.enable_intent()
        example = SHOPPING_CONTRACT["examples"]["addExplicit"]
        purchase = SHOPPING_CONTRACT["examples"]["purchase"]["result"]["proposal"]
        add = example["result"]["proposal"]
        cases = (
            ("shopping.add", {"listName": "Navidad", "items": [{"name": "leche", "quantity": "3 litros"}]}),
            ("shopping.add", {"listName": "Navidad", "items": [{"name": "turrón", "quantity": "2 litros"}]}),
            ("shopping.add", {"listName": "Navidad", "items": [{"name": "leche", "note": "invented"}]}),
            ("shopping.add", {"listName": "Despensa", "items": [{"name": "leche"}]}),
            ("shopping.add", {"listName": "Navidad", "items": [{"name": "café"}]}),
            ("shopping.add", {"listName": "Navidad", "items": [{"name": "leche"}, {"name": " LECHE "}]}),
            ("shopping.add", {**add["arguments"], "items": [{"name": str(i)} for i in range(6)]}),
            ("shopping.add", {**add["arguments"], "listId": str(uuid.uuid4())}),
            ("shopping.add", {**add["arguments"], "executed": True}),
            ("shopping.purchase", {**purchase["arguments"], "purchased": False}),
            ("shopping.purchase", {"listName": "Navidad", "items": [{"name": "leche"}]}),
            ("shopping.purchase", {**purchase["arguments"], "items": [{"name": str(uuid.uuid4())}]}),
        )
        for kind, arguments in cases:
            request = self.intent_request(protocol=SHOPPING_CONTRACT["protocol"], text=example["request"]["text"],
                                          allowedIntents=[kind])
            self.model.selection = json.dumps({"kind": kind, "arguments": arguments})
            expected = {**INTENT_CONTRACT["unavailable"], "protocol": request["protocol"],
                        "turnId": request["turnId"], "code": "invalid_model_reply"}
            self.assertEqual((200, expected), self.send(request, INTENT_ROUTE))

        request = self.intent_request(protocol=SHOPPING_CONTRACT["protocol"], text="Añade 2 litros de lece y 3 turrones a Navidad",
                                      allowedIntents=["shopping.add"])
        self.model.selection = json.dumps({"kind": "shopping.add", "arguments": {"listName": "Navidad",
                                          "items": [{"name": "leche", "quantity": "3"},
                                                    {"name": "turrones", "quantity": "2 litros"}]}})
        self.assertEqual("invalid_model_reply", self.send(request, INTENT_ROUTE)[1]["code"])

        request = self.intent_request(protocol=SHOPPING_CONTRACT["protocol"], text="Añade leche y turrón a Navidad",
                                      allowedIntents=["shopping.add"])
        self.model.selection = json.dumps({"kind": "shopping.add", "arguments": {"listName": "Navidad",
                                          "items": [{"name": "leche y turrón"}]}})
        reply = self.send(request, INTENT_ROUTE)[1]
        self.assertIsNone(reply["proposal"])
        self.assertEqual({"reason": "ambiguous_request", "choices": None}, reply["clarification"])

    def test_family_intent_replay_survives_restart_without_consuming_document_request_id(self):
        self.enable_intent()
        self.model.selection = json.dumps(INTENT_CONTRACT["agendaProposed"]["proposal"])
        request = self.intent_request()
        self.assertEqual(200, self.send(request, INTENT_ROUTE)[0])
        self.restart()
        repeated = self.intent_request(turnId=request["turnId"])
        self.assertEqual((409, {"code": "replay"}), self.send(repeated, INTENT_ROUTE))
        self.assertEqual(1, len(self.model.requests))
        self.model.selection = json.dumps({"quotes": CONTRACT["answered"]["quotes"]})
        self.assertEqual(200, self.send(self.request(requestId=request["turnId"]))[0])
        self.assertEqual(2, len(self.model.requests))

    def test_family_intent_revocation_withholds_a_proposal(self):
        self.enable_intent()
        self.model.selection = json.dumps(INTENT_CONTRACT["agendaProposed"]["proposal"])
        request = self.intent_request()
        result = []
        self.model.release.clear()
        worker = threading.Thread(target=lambda: result.append(self.send(request, INTENT_ROUTE)), daemon=True)
        worker.start()
        try:
            self.assertTrue(self.model.entered.wait(5))
            self.set_policy([self.grant])
        finally:
            self.model.release.set()
            worker.join(8)
        self.assertEqual([(403, {"code": "scope-denied"})], result)
        self.assertEqual(1, len(self.model.requests))

    def test_literal_answer_is_attributed_and_leaves_no_payload(self):
        request = self.request()
        if self.consumer:
            env = {**os.environ, "HERD_DOCUMENT_URL": f"https://127.0.0.1:{self.port}{ROUTE}",
                   **{f"HERD_DOCUMENT_{name}": str(self.pki / path) for name, path in
                      (("CA", "ca.pem"), ("CERT", "domusmind.pem"), ("KEY", "domusmind.key"))}}
            result = json.loads(subprocess.run(self.consumer, input=json.dumps(request), capture_output=True,
                                                text=True, timeout=25, check=True, env=env).stdout)
        else:
            status, result = self.send(request)
            self.assertEqual(200, status, result)
        self.assertEqual(request["requestId"], result["requestId"])
        self.assertEqual((REQUEST["protocol"], MODEL, "answered"), (result["protocol"], result["model"], result["status"]))
        self.assertRegex(result["executionId"], "^[0-9a-f]{32}$")
        for quote in result["quotes"]:
            self.assertEqual(request["evidence"][0]["id"], quote["evidenceId"])
            self.assertIn(quote["text"], request["evidence"][0]["text"])
        self.assertTrue(any("13:30" in quote["text"] for quote in result["quotes"]))
        if self.model is not None:
            self.assertEqual(CONTRACT["answered"]["quotes"], result["quotes"])
            self.assertEqual(1, len(self.model.requests))
            prompt = self.model.requests[0]
            self.assertNotIn("tools", prompt)
            self.assertNotIn("tool_choice", prompt)
            self.assertNotIn("credentials", prompt)
            self.assertNotIn(request["audience"]["id"], json.dumps(prompt))
            self.assertNotIn(request["householdId"], json.dumps(prompt))
            self.assertLessEqual(prompt["max_tokens"], 384)
        control = self.gateway.dir / "control"
        run = json.loads((control / "runs.json").read_text())[result["executionId"]]
        self.assertEqual(("domusmind-documents", True, 1, 0),
                         (run["principal"], run["closed"], run["iterations"], run["tools"]))
        audit = [json.loads(line) for line in (control / "audit.jsonl").read_text().splitlines()]
        self.assertTrue(any(event["execution"] == result["executionId"] and event["code"] == "document-answer-admitted" and
                            event["correlation"] == uuid.UUID(request["requestId"]).hex for event in audit))
        self.gateway.log.seek(0)
        persisted = self.gateway.log.read().encode()
        persisted += b"\n".join(path.read_bytes() for path in control.glob("*") if path.is_file())
        for marker in (request["question"], request["evidence"][0]["text"], request["evidence"][0]["id"],
                       request["householdId"], request["audience"]["id"], *[item["text"] for item in result["quotes"]]):
            self.assertNotIn(marker.encode(), persisted)
        self.assertFalse((control / "pack-conversations.json").exists())
        if self.real_model:
            print(json.dumps({"model": result["model"], "executionId": result["executionId"],
                              "quoteCount": len(result["quotes"]), "calls": 1, "tools": 0}))

    def test_scope_and_tls_deny_another_client_household_member_or_purpose(self):
        member = str(uuid.uuid4())
        self.assertEqual((403, {"code": "scope-denied"}), self.send(self.request(householdId=str(uuid.uuid4()))))
        self.assertEqual((403, {"code": "scope-denied"}), self.send(self.request(audience={"kind": "personal", "id": member})))
        self.assertEqual((400, {"code": "invalid-request"}),
                         self.send(self.request(audience={"kind": "telegram", "id": REQUEST["audience"]["id"]})))
        for certificate in (None, "other"):
            # The TLS rejection can close the socket while the client is still doing I/O.
            with (
                closing(self.tls(certificate)) as connection,
                self.assertRaises((ssl.SSLError, http.client.RemoteDisconnected, BrokenPipeError)),
            ):
                connection.request("GET", ROUTE)
                connection.getresponse()
        for route in ("/family/v1/synthesize", "/operator/connections", ROUTE + "?purpose=agenda"):
            self.assertEqual((404, {"code": "not-found"}), self.send(self.request(), route))
        self.assertEqual([], self.model.requests)
        self.set_policy([self.grant, {**self.grant, "audience": {"kind": "personal", "id": member}}])
        self.assertEqual(200, self.send(self.request(audience={"kind": "personal", "id": member}))[0])

    def test_personal_grant_cannot_authorize_group_with_the_same_id(self):
        group_with_member_id = {"kind": "telegram-group", "id": self.grant["audience"]["id"]}
        self.assertEqual((403, {"code": "scope-denied"}), self.send(self.request(audience=group_with_member_id)))
        self.assertEqual([], self.model.requests)

    def test_group_grant_rejects_a_different_household_pairing_or_audience_kind(self):
        group = GROUP_CONTRACT["request"]["audience"]
        self.set_policy([{**self.grant, "audience": group}])
        for overrides in ({"householdId": str(uuid.uuid4()), "audience": group},
                          {"audience": {"kind": "telegram-group", "id": str(uuid.uuid4())}},
                          {"audience": {"kind": "personal", "id": group["id"]}}):
            with self.subTest(overrides=overrides):
                self.assertEqual((403, {"code": "scope-denied"}), self.send(self.request(**overrides)))
        self.assertEqual([], self.model.requests)

    def test_group_grant_returns_literal_quote_alongside_existing_personal_grant(self):
        group_request = GROUP_CONTRACT["request"]
        self.set_policy([self.grant, {**self.grant, "audience": group_request["audience"]}])
        for contract in (GROUP_CONTRACT, CONTRACT):
            example = contract["request"]
            request = self.request(audience=example["audience"], question=example["question"], evidence=example["evidence"])
            status, answer = self.send(request)
            self.assertEqual(200, status, answer)
            self.assertEqual(request["requestId"], answer["requestId"])
            self.assertEqual(example["protocol"], answer["protocol"])
            self.assertEqual("answered", answer["status"])
            self.assertEqual(contract["answered"]["quotes"], answer["quotes"])
        self.assertEqual(2, len(self.model.requests))
        prompt = json.dumps(self.model.requests[0])
        self.assertNotIn(group_request["audience"]["id"], prompt)
        self.assertNotIn("telegram-group", prompt)
        self.assertNotIn("tools", self.model.requests[0])

    def test_replay_survives_restart_and_changed_timestamps(self):
        request = self.request()
        self.assertEqual(200, self.send(request)[0])
        self.assertEqual((409, {"code": "replay"}), self.send(request))
        self.restart()
        self.assertEqual((409, {"code": "replay"}), self.send(self.request(requestId=request["requestId"])))
        self.assertEqual(1, len(self.model.requests))

    def test_revocation_in_flight_withholds_quotes(self):
        result = []
        request = self.request()
        self.model.release.clear()
        worker = threading.Thread(target=lambda: result.append(self.send(request)), daemon=True)
        worker.start()
        try:
            self.assertTrue(self.model.entered.wait(5))
            self.assertEqual((409, {"code": "replay"}), self.send(request))
            self.set_policy([{**self.grant, "audience": {"kind": "personal", "id": str(uuid.uuid4())}}])
        finally:
            self.model.release.set()
            worker.join(8)
        self.assertEqual([(403, {"code": "scope-denied"})], result)
        self.assertEqual(1, len(self.model.requests))

    def test_invalid_or_expired_input_never_dispatches(self):
        for overrides in ({"evidence": []}, {"evidence": REQUEST["evidence"] * 2},
                          {"evidence": [{"id": "bound", "text": "é" * 6145}]},
                          {"question": "é" * 1025}, {"protocol": "herd-family/1"},
                          {"expiresAtUtc": "2026-12-01T04:00:00Z"}, {"issuedAtUtc": "2026-12-01T04:00:00Z"}):
            self.assertEqual((400, {"code": "invalid-request"}), self.send(self.request(**overrides)))
        invalid = json.dumps(self.request()).replace('"question":', '"question":"other","question":').encode()
        self.assertEqual((400, {"code": "invalid-request"}), self.send(invalid))
        self.assertEqual((413, {"code": "request-too-large"}), self.send(b"x" * (CONTRACT["limits"]["bodyBytes"] + 1)))
        self.assertEqual([], self.model.requests)

    def test_relative_household_dates_require_a_concrete_date_before_inference(self):
        menu = [{"id": "menu", "text": "Lunes: sopa. Martes: arroz. Miércoles: fruta."}]
        for question in ("¿Qué comen hoy?", "What do they eat today?", "¿Qué menú hay mañana?",
                         "¿Y el próximo lunes?", "What is on the menu this Friday?",
                         "¿Cuál es el menú de la semana que viene?"):
            with self.subTest(question=question):
                self.assertEqual((422, {"code": "concrete-date-required"}),
                                 self.send(self.request(question=question, evidence=menu)))
        self.assertEqual([], self.model.requests)
        state = self.gateway.dir / "control"
        self.assertFalse((state / "document-answer-requests.json").exists())
        self.assertEqual(200, self.send(self.request(question="¿Qué dice el horario para primaria el 22 de diciembre?"))[0])
        self.assertEqual(200, self.send(self.request(question="¿Qué dice el horario para media mañana?"))[0])
        self.assertEqual(2, len(self.model.requests))

    def test_exhausted_run_budget_is_distinct_from_provider_failure(self):
        manifest_path = self.gateway.dir / "agents/shepherd/agent.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["budgets"]["maxRunsPerHour"] = 1
        manifest_path.write_text(json.dumps(manifest))
        self.restart()
        self.assertEqual(200, self.send(self.request())[0])

        self.restart()
        self.assertEqual((429, {"code": "run-budget-exceeded"}), self.send(self.request()))
        self.assertEqual(1, len(self.model.requests))

    def test_unavailable_invalid_and_insufficient_results_are_distinct(self):
        self.model.selection = '{"quotes":[]}'
        status, reply = self.send(self.request())
        self.assertEqual((200, "insufficient_evidence", []), (status, reply["status"], reply["quotes"]))
        quote = CONTRACT["answered"]["quotes"][0]
        for output in (None, "[1]", '{"quotes":[],"answer":"invented"}', '{"quotes":[],"quotes":[]}',
                       json.dumps({"quotes": [dict(quote, evidenceId="wrong")]}),
                       json.dumps({"quotes": [dict(quote, text="14:30")]}),
                       json.dumps({"quotes": [quote, quote]})):
            self.model.selection = output
            self.assertEqual((503, CONTRACT["unavailable"]), self.send(self.request()))
        self.model.selection = '{"quotes":[]}'
        self.model.model_override = "other"
        self.assertEqual((503, CONTRACT["unavailable"]), self.send(self.request()))
        self.model.model_override = None
        self.model.status = 503
        self.assertEqual((503, CONTRACT["unavailable"]), self.send(self.request()))


if __name__ == "__main__":
    if "--real-model" in sys.argv or "--consumer" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--real-model", action="store_true")
        parser.add_argument("--consumer", nargs=argparse.REMAINDER)
        args = parser.parse_args()
        DocumentAnswersIntegration.real_model = args.real_model
        DocumentAnswersIntegration.consumer = args.consumer
        suite = unittest.TestSuite([DocumentAnswersIntegration("test_literal_answer_is_attributed_and_leaves_no_payload")])
        sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    unittest.main()
