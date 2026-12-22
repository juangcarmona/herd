"""Owl native broker, scoped context and receipt lifecycle over real loopback mTLS."""

from contextlib import closing
import datetime as dt
import http.client
import json
import os
import ssl
import threading
import unittest
import uuid
from unittest.mock import patch

import test_document_answers_integration as documents
from test_family_channel_integration import SelectionModel

GOLDEN = json.loads((documents.ROOT / "tests/fixtures/owl-context-contract.json").read_text())
EXAMPLES = GOLDEN["examples"]
TURN = GOLDEN["turnRoute"]
ACK = GOLDEN["ackRoute"]
CONTEXT = GOLDEN["contextRoute"]


class RoutedModel(SelectionModel):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append(data)
        system = data["messages"][0]["content"]
        key = "owl" if "You are Owl" in system else "rooster" if "You are Rooster" in system else "squirrel"
        self.server.roles.append(key)
        output = self.server.outputs[key]
        payload = json.dumps({"model": data["model"], "choices": [{"finish_reason": "stop",
            "message": {"role": "assistant", "content": json.dumps(output)}}],
            "usage": {"prompt_tokens": 64, "completion_tokens": 10, "total_tokens": 74}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class OwlContextIntegration(unittest.TestCase):
    def setUp(self):
        import http.server
        import tempfile
        from pathlib import Path
        from local_tls_fixture import create_local_pki, fingerprint, loopback_port

        self.pki = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="herd-owl-", dir="/tmp")))
        create_local_pki(self.pki, ["consumer"])
        self.tls = ssl.create_default_context(cafile=str(self.pki / "ca.pem"))
        self.tls.load_cert_chain(str(self.pki / "consumer.pem"), str(self.pki / "consumer.key"))
        self.port = loopback_port()
        self.actor = EXAMPLES["create"]["request"]["actorId"]
        self.policy = self.pki / "policy.json"
        grant = {key: EXAMPLES["create"]["request"][key] for key in ("householdId", "audience")}
        grant.update(purpose="document-answer", certificateSha256=fingerprint(self.pki / "consumer.pem"))
        self.policy.write_text(json.dumps({"grants": [grant]}))
        self.policy.chmod(0o600)
        self.model = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RoutedModel)
        self.model.roles, self.model.requests, self.model.outputs = [], [], {}
        threading.Thread(target=self.model.serve_forever, daemon=True).start()
        self.addCleanup(self.model.server_close)
        self.addCleanup(self.model.shutdown)

        def configure(config, _, __):
            config["inferenceProfiles"]["local"].update(endpoint=f"http://127.0.0.1:{self.model.server_port}/v1", model="qwen4-ninfer")
            config["documentAnswers"] = {"listenAddress": "127.0.0.1", "port": self.port,
                "enableIntentPlanning": True, "enableOwlCoordination": True, "certificateFile": str(self.pki / "server.pem"),
                "privateKeyFile": str(self.pki / "server.key"), "trustCertificateFile": str(self.pki / "ca.pem"),
                "policyFile": str(self.policy)}
        with patch.dict(os.environ, {k:v for k,v in os.environ.items()
                                    if not k.startswith(("HERD_", "OTEL_")) and k != "TMPDIR"}, clear=True):
            self.gateway = documents.Fixture(identity="shepherd", real=True, configure=configure)
        self.addCleanup(self.gateway.close)
        snapshot = self.gateway.dir / "control/owl-family-context-v1.json"
        self.assertEqual({"version": 1, "actors": {}}, json.loads(snapshot.read_text()))
        self.assertEqual(0o600, snapshot.stat().st_mode & 0o777)

    def send(self, route, **fields):
        source = EXAMPLES["create"]["request"]
        now = dt.datetime.now(dt.timezone.utc)
        body = {key: source[key] for key in ("protocol", "householdId", "audience")}
        body.update(actorId=self.actor, requestId=str(uuid.uuid4()), issuedAtUtc=now.isoformat(),
                    expiresAtUtc=(now + dt.timedelta(seconds=45)).isoformat(), **fields)
        with closing(http.client.HTTPSConnection("127.0.0.1", self.port, context=self.tls)) as connection:
            connection.request("POST", route, json.dumps(body), {"Content-Type": "application/json"})
            response = connection.getresponse()
            self.assertEqual("no-store", response.getheader("Cache-Control"))
            return response.status, json.loads(response.read())

    def turn(self, text, kind, arguments, domain="shopping", **fields):
        role = "rooster" if domain == "agenda" else "squirrel"
        self.model.outputs = {"owl": {"domain": domain, "topic": arguments if domain == "resume" else None},
                              role: {"kind": kind, "arguments": arguments}}
        request = {"text": text, "householdDate": "2026-12-22",
                   "allowedIntents": EXAMPLES["create"]["request"]["allowedIntents"], **fields}
        status, response = self.send(TURN, **request)
        self.assertEqual(200, status, response)
        self.assertEqual("owl", response["coordinator"]["animal"])
        if domain != "resume":
            child = response["specialist"]
            self.assertEqual(role, child["animal"])
            self.assertEqual(response["coordinator"]["executionId"], child["parentExecutionId"])
            self.assertNotEqual(child["executionId"], child["parentExecutionId"])
        return response

    def ack(self, turn, resource=None, outcome="applied", receipt=None):
        receipt = receipt or str(uuid.uuid4())
        status, result = self.send(ACK, turnId=turn["turnId"], receiptId=receipt, outcome=outcome, resource=resource)
        self.assertEqual(200, status, result)
        return result

    def create(self, name):
        return self.turn(f"Crea {name}", "shopping.create", {"name": name})

    def add(self, name, list_name=None, **fields):
        text = f"Añade {name}" if list_name is None else f"Añade {name} a {list_name}"
        return self.turn(text, "shopping.add", {"items": [{"name": name}], "listName": list_name}, **fields)

    def test_scoped_context_delegation_and_restart_transcript(self):
        nav = {"id": str(uuid.uuid4()), "name": "Navidad"}
        week = {"id": str(uuid.uuid4()), "name": "Compra semanal"}
        nav_receipt = self.ack(self.create("Navidad"), nav)
        self.assertEqual(nav["id"], (self.add("leche"))["target"]["resourceId"])
        week_receipt = self.ack(self.create("Compra semanal"), week)
        self.assertEqual(week["id"], (self.add("pan"))["target"]["resourceId"])
        agenda = self.turn("¿Qué toca hoy?", "agenda.read", {"day": "hoy", "scope": "household", "byMember": False},
                           "agenda", householdDate="2026-12-14", allowedIntents=["agenda.read"])
        self.assertEqual("2026-12-14", agenda["proposal"]["arguments"]["date"])
        self.ack(agenda, outcome="read")
        self.assertEqual(week["id"], (self.add("pan"))["target"]["resourceId"])
        resume = self.turn("Volvamos a Navidad", None, "Navidad", "resume")
        self.assertEqual("resumed", resume["status"])
        self.assertIsNone(resume["target"])
        self.assertEqual("Navidad", resume["lookupListName"])
        self.ack(resume, nav, "read")
        documents.DocumentAnswersIntegration.restart(self)
        self.assertEqual(nav["id"], self.add("turrón")["target"]["resourceId"])
        reply = self.add("huevos", replyToReceiptId=week_receipt["receiptId"])
        self.assertEqual(week["id"], reply["target"]["resourceId"])
        self.ack(reply, outcome="canceled")
        self.assertEqual(nav["id"], self.add("pera")["target"]["resourceId"])
        purchase = self.turn("Marca leche comprada en Navidad", "shopping.purchase",
                          {"listName": "Navidad", "items": [{"name": "leche"}], "purchased": True})
        self.assertIsNone(purchase["target"])
        self.ack(purchase, nav)
        for resource in (nav, week):
            pending = self.turn(f"Qué falta en {resource['name']}", "shopping.pending", {"listName": resource["name"]})
            self.assertIsNone(pending["target"])
            self.assertEqual(resource["name"], pending["proposal"]["arguments"]["listName"])
        explicit = self.add("queso", "Navidad", replyToReceiptId=week_receipt["receiptId"])
        self.assertIsNone(explicit["target"])
        self.ack(explicit, nav)
        unknown = str(uuid.uuid4())
        self.assertEqual("unknown_reply", self.add("miel", replyToReceiptId=unknown)["reason"])
        explicit = self.add("miel", "Compra semanal", replyToReceiptId=unknown)
        self.assertIsNone(explicit["target"])
        self.ack(explicit, week)
        self.actor = str(uuid.uuid4())
        self.assertEqual("missing_list", self.add("huevos")["reason"])
        self.assertEqual("unknown_reply", self.add("huevos", replyToReceiptId=nav_receipt["receiptId"])["reason"])
        durable = (self.gateway.dir / "control/owl-family-context-v1.json").read_text()
        self.assertNotIn("Añade", durable)
        self.assertNotIn("leche", durable)
        self.assertTrue(all("tools" not in request for request in self.model.requests))

    def test_late_receipts_choices_scope_and_reset(self):
        first = self.create("Navidad")
        second = self.create("Compra semanal")
        week = {"id": str(uuid.uuid4()), "name": "Compra semanal"}
        nav = {"id": str(uuid.uuid4()), "name": "Navidad"}
        self.ack(second, week)
        receipt = self.ack(first, nav)
        self.assertEqual(receipt, self.ack(first, nav, receipt=receipt["receiptId"]))
        self.assertEqual(week["id"], self.add("pan")["target"]["resourceId"])
        current = self.actor
        self.assertEqual(200, self.send(CONTEXT, action="close")[0])
        offered = self.add("pan")
        self.assertEqual("choose_topic", offered["reason"])
        choice = {"turnId": offered["turnId"], "topicId": offered["choices"][0]["topicId"]}
        self.assertIn(offered["choices"][0]["resourceId"], (nav["id"], week["id"]))
        self.actor = str(uuid.uuid4())
        self.assertEqual(409, self.send(TURN, text="Añade pan", allowedIntents=["shopping.add"], choice=choice)[0])
        self.actor = current
        next_turn = self.add("pan", choice=choice)
        self.assertEqual(409, self.send(TURN, text="Añade pan", allowedIntents=["shopping.add"], choice=choice)[0])
        self.ack(next_turn, outcome="target_unavailable")
        self.assertEqual("target_unavailable", self.add("pan")["reason"])
        waiting = self.create("Otras compras")
        self.assertEqual(200, self.send(CONTEXT, action="reset")[0])
        self.assertEqual(409, self.send(ACK, turnId=waiting["turnId"], receiptId=str(uuid.uuid4()), outcome="applied",
                        resource={"id":str(uuid.uuid4()), "name":"Otras compras"})[0])
        accented = {"id":str(uuid.uuid4()), "name":"é" * 200}
        self.assertEqual(accented["name"], self.ack(self.create("Compras"), accented)["target"]["name"])

    def test_explicit_case_collision_clock_choices_and_revocation(self):
        nav_upper = {"id":str(uuid.uuid4()), "name":"Navidad"}
        nav_lower = {"id":str(uuid.uuid4()), "name":"navidad"}
        self.ack(self.create("Navidad"), nav_upper)
        self.ack(self.create("navidad"), nav_lower)
        explicit = self.add("pan", "Navidad")
        self.assertIsNone(explicit["target"])
        self.ack(explicit, nav_lower)
        self.assertEqual(200, self.send(CONTEXT, action="close")[0])
        collision = self.add("pan")
        self.assertEqual("choose_topic", collision["reason"])
        self.assertEqual({nav_upper["id"], nav_lower["id"]}, {choice["resourceId"] for choice in collision["choices"]})
        picked = next(choice for choice in collision["choices"] if choice["resourceId"] == nav_upper["id"])
        proposal = self.add("pan", choice={"turnId":collision["turnId"], "topicId":picked["topicId"]})
        self.assertEqual(nav_upper["id"], proposal["target"]["resourceId"])
        clock = self.turn("Añade que hoy tengo ensayo a las8", "agenda.create",
                          {"title":"ensayo", "date":"2026-12-22", "time":"20:00"}, "agenda")
        self.assertEqual(["08:00", "20:00"], clock["clockChoices"])

        personal = self.turn("¿Qué tengo yo hoy en mi agenda?", "agenda.read", {"day":"hoy", "scope":"self"},
                             "agenda", allowedIntents=["agenda.read"])
        self.assertEqual("unsupported", personal["status"])
        self.assertIsNone(personal["proposal"])

        pending = self.create("Otra lista")
        self.policy.write_text(json.dumps({"grants": []}))
        try:
            denied = self.send(ACK, turnId=pending["turnId"], receiptId=str(uuid.uuid4()), outcome="applied",
                               resource={"id":str(uuid.uuid4()), "name":"Otra lista"})
        except (ssl.SSLError, BrokenPipeError, http.client.RemoteDisconnected):
            return
        self.assertEqual((403, {"code":"scope-denied"}), denied)

    def test_six_remembered_topics_reach_consumer_visibility_filter(self):
        fixture = GOLDEN["examples"]["sixTopicsAfterScopeChange"]
        resources = fixture["storedResources"]
        for resource in resources:
            self.ack(self.create(resource["name"]), resource)
        self.assertEqual(200, self.send(CONTEXT, action="close")[0])
        offered = self.add("pan")
        self.assertEqual("choose_topic", offered["reason"])
        self.assertEqual({value["id"] for value in resources}, {choice["resourceId"] for choice in offered["choices"]})
        # DomusMind performs the live list check. Preserve all candidates at the wire boundary.
        authorized = set(fixture["liveAuthorizedResourceIds"])
        retained = [choice["resourceId"] for choice in offered["choices"] if choice["resourceId"] in authorized]
        self.assertEqual(fixture["liveAuthorizedResourceIds"], retained)

    def test_explicit_resume_without_remembered_topic_uses_a_trusted_lookup_receipt(self):
        fixture = GOLDEN["examples"]["resumeExistingList"]
        resource, = fixture["preexistingSharedResources"]
        resume = self.turn("Volvamos a Navidad", None, "Navidad", "resume")
        self.assertEqual("resumed", resume["status"])
        self.assertEqual("Navidad", resume["lookupListName"])
        self.assertIsNone(resume["specialist"])
        self.assertIsNone(resume["target"])
        self.assertEqual("missing_list", self.add("pera")["reason"])
        wrong_resource = {"id": str(uuid.uuid4()), "name": "Lista distinta"}
        self.assertEqual(409, self.send(ACK, turnId=resume["turnId"], receiptId=str(uuid.uuid4()), outcome="read",
                                       resource=wrong_resource)[0])
        self.ack(resume, resource, "read")
        self.assertEqual(resource["id"], self.add("pera")["target"]["resourceId"])

    def test_explicit_live_name_rebinds_after_choice_without_ack(self):
        old = {"id":str(uuid.uuid4()), "name":"Navidad"}
        current = {"id":str(uuid.uuid4()), "name":"Navidad"}
        old_receipt = self.ack(self.create("Navidad"), old)
        self.ack(self.create("Compra semanal"), {"id":str(uuid.uuid4()), "name":"Compra semanal"})
        self.assertEqual(200, self.send(CONTEXT, action="close")[0])
        filtered = self.add("pan")
        self.assertEqual("choose_topic", filtered["reason"])
        # A filtered choice has no concrete target, so the consumer sends no completion.
        explicit = self.add("pan", "Navidad", replyToReceiptId=old_receipt["receiptId"])
        self.assertIsNone(explicit["target"])
        self.assertEqual(current["id"], self.ack(explicit, current)["target"]["resourceId"])
        implicit = self.add("leche")
        self.assertEqual(current["id"], implicit["target"]["resourceId"])
        old_reply = self.add("turrón", replyToReceiptId=old_receipt["receiptId"])
        self.assertEqual(old["id"], old_reply["target"]["resourceId"])
        self.assertEqual(409, self.send(ACK, turnId=old_reply["turnId"], receiptId=str(uuid.uuid4()),
                                       outcome="applied", resource=current)[0])
