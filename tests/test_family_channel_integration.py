"""Family service, gateway and bounded provider tests over real loopback TLS."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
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

from local_tls_fixture import fingerprint, loopback_port, create_local_pki
from test_process_integration import DOTNET, ROOT, Fixture, uds

HOUSEHOLD = "a5bc9dbd-43e4-4d08-9e87-9d977d671d89"
AUDIENCE = "7ef42957-14d0-4298-a330-7d2ca3eb8e09"
DAY = "2026-12-22"
QUESTION = "¿Qué compromiso de hoy parece requerir desplazamiento?"
APPOINTMENT = "SYNTHETIC_ Visita presencial al centro médico"
REMOTE = "SYNTHETIC_ Videollamada desde casa"


class SelectionModel(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append(data)
        self.server.entered.set()
        if not self.server.release.wait(5):
            self.send_error(500)
            return
        if self.server.status != 200:
            self.send_error(self.server.status)
            return
        choice = {"message": {"role": "assistant", "content": self.server.selection}, "finish_reason": "stop"}
        raw = json.dumps({"model": self.server.model_override or data["model"], "choices": [choice],
                          "usage": {"prompt_tokens": 64, "completion_tokens": 3, "total_tokens": 67}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class FamilyChannelIntegration(unittest.TestCase):
    real_model = False
    consumer = None

    def setUp(self):
        self.pki = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="herd-family-", dir="/tmp")))
        create_local_pki(self.pki, ["domusmind", "other"])
        self.port = loopback_port()
        self.policy = self.pki / "policy.json"
        self.grant = {"certificateSha256": fingerprint(self.pki / "domusmind.pem"),
                      "householdId": HOUSEHOLD, "audienceId": AUDIENCE, "operations": ["agenda", "lists"]}
        self.set_policy([self.grant])
        self.model = None
        if not self.real_model:
            self.model = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SelectionModel)
            self.model.requests = []
            self.model.entered = threading.Event()
            self.model.release = threading.Event()
            self.model.release.set()
            self.model.status = 200
            self.model.selection = "[1]"
            self.model.model_override = None
            threading.Thread(target=self.model.serve_forever, daemon=True).start()
            self.addCleanup(self.model.server_close)
            self.addCleanup(self.model.shutdown)

        def configure(config, directory, _agents):
            if self.model is not None:
                config["inferenceProfiles"]["local"].update(
                    endpoint=f"http://127.0.0.1:{self.model.server_port}/v1", model="fixture-local")
            else:
                config["inferenceProfiles"]["local"].update(
                    endpoint="http://127.0.0.1:12415/v1", model="qwen4-ninfer", timeoutSeconds=20)
            config["familySynthesis"] = {
                "listenAddress": "127.0.0.1", "port": self.port,
                "certificateFile": str(self.pki / "server.pem"), "privateKeyFile": str(self.pki / "server.key"),
                "trustCertificateFile": str(self.pki / "ca.pem"), "policyFile": str(self.policy)
            }
            config["pack"] = {"enabled": True, "firstResponder": "shepherd", "grants": []}
            self.runtime = directory / "runtime.json"

        clean = {key: value for key, value in os.environ.items()
                 if not key.startswith("OTEL_") and key not in {"HERD_OPERATOR_HOST", "HERD_AGENT_CATALOG",
                                                                 "HERD_ALLOW_APPLY", "HERD_OTLP_LOGS", "TMPDIR"}}
        with patch.dict(os.environ, clean, clear=True):
            self.gateway = Fixture(identity="shepherd", configure=configure)
        self.addCleanup(self.gateway.close)

    def set_policy(self, grants):
        pending = self.policy.with_suffix(".tmp")
        pending.write_text(json.dumps({"grants": grants}))
        pending.chmod(0o600)
        pending.replace(self.policy)

    def request(self, **overrides):
        return {"protocol": "herd-family/1", "requestId": str(uuid.uuid4()),
                "issuedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                "householdId": HOUSEHOLD, "audienceId": AUDIENCE, "operation": "agenda",
                "date": DAY, "timeZone": "Europe/Madrid", "status": "ok", "question": QUESTION,
                "rows": [{"title": APPOINTMENT, "time": "09:00"}, {"title": REMOTE, "time": "17:00"}],
                **overrides}

    def tls(self, certificate="domusmind"):
        context = ssl.create_default_context(cafile=str(self.pki / "ca.pem"))
        if certificate:
            context.load_cert_chain(str(self.pki / f"{certificate}.pem"), str(self.pki / f"{certificate}.key"))
        return http.client.HTTPSConnection("127.0.0.1", self.port, context=context, timeout=25)

    def send(self, body, path="/family/v1/synthesize"):
        with closing(self.tls()) as connection:
            connection.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
            response = connection.getresponse()
            raw = response.read()
            return response.status, json.loads(raw) if raw else None

    def restart(self):
        self.gateway.process.terminate()
        self.gateway.process.wait(8)
        self.gateway.process = subprocess.Popen([DOTNET, str(ROOT / "src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll")],
            env=self.gateway.env, stdout=self.gateway.log, stderr=subprocess.STDOUT)
        for _ in range(120):
            if self.gateway.process.poll() is not None:
                break
            try:
                if uds(self.gateway.socket, "/health/live")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(.05)
        self.gateway.log.seek(0)
        self.fail(self.gateway.log.read())

    def test_external_process_gets_grounded_specialist_reply(self):
        request = self.request()
        endpoint = f"https://127.0.0.1:{self.port}/family/v1/synthesize"
        trust = str(self.pki / "ca.pem")
        leaf = str(self.pki / "domusmind.pem")
        key = str(self.pki / "domusmind.key")
        command = self.consumer or [
            "curl", "--silent", "--show-error", "--fail-with-body", "--noproxy", "*", "--max-time", "25",
            "--cacert", trust, "--cert", leaf, "--key", key,
            "--header", "Content-Type: application/json", "--data-binary", "@-", endpoint]
        received = subprocess.run(command, input=json.dumps(request), capture_output=True, text=True,
            timeout=45, check=True, env={**os.environ, "HERD_FAMILY_URL": endpoint, "HERD_FAMILY_CA": trust,
                                          "HERD_FAMILY_CERT": leaf, "HERD_FAMILY_KEY": key})
        result = json.loads(received.stdout)
        self.assertEqual(request["requestId"], result["requestId"])
        self.assertEqual("ok", result["status"], result)
        self.assertEqual("Herd · Shepherd", result["producer"])
        self.assertEqual("DomusMind", result["source"])
        self.assertEqual(f"Agenda · {DAY} · Europe/Madrid\n• 09:00 · {APPOINTMENT}", result["text"])
        self.assertRegex(result["executionId"], "^[0-9a-f]{32}$")
        if self.model is not None:
            self.assertEqual("fixture-local", result["model"])
            self.assertEqual(1, len(self.model.requests))
            payload = self.model.requests[0]
            self.assertNotIn("tools", payload)
            self.assertNotIn("tool_choice", payload)
            self.assertEqual("fixture-local", payload["model"])
            self.assertLessEqual(payload["max_tokens"], 512)
        control = self.gateway.dir / "control"
        runs = json.loads((control / "runs.json").read_text())
        self.assertTrue(runs[result["executionId"]]["closed"])
        self.assertEqual("domusmind-family", runs[result["executionId"]]["principal"])
        self.assertEqual(0, runs[result["executionId"]]["tools"])
        self.assertEqual(1, runs[result["executionId"]]["iterations"])
        audit = [json.loads(line) for line in (control / "audit.jsonl").read_text().splitlines()]
        self.assertTrue(any(event["execution"] == result["executionId"] and
                            event["code"] == "family-selection-admitted" and
                            event["correlation"] == uuid.UUID(request["requestId"]).hex for event in audit))
        self.gateway.log.seek(0)
        persisted = self.gateway.log.read().encode()
        persisted += b"\n".join(path.read_bytes() for path in control.glob("*") if path.is_file())
        for marker in (QUESTION, APPOINTMENT, REMOTE, HOUSEHOLD, AUDIENCE):
            self.assertNotIn(marker.encode(), persisted)
        self.assertFalse((control / "pack-conversations.json").exists())
        if self.real_model:
            print(json.dumps({"executionId": result["executionId"], "model": result["model"], "status": result["status"],
                              "selected": 1, "tools": 0, "calls": 1}))

    def test_scope_and_tls_denial_precede_inference(self):
        for change in ({"householdId": str(uuid.uuid4())}, {"audienceId": str(uuid.uuid4())}):
            self.assertEqual((403, {"code": "scope-denied"}), self.send(self.request(**change)))
        self.set_policy([{**self.grant, "operations": ["lists"]}])
        self.assertEqual((403, {"code": "scope-denied"}), self.send(self.request()))
        with closing(self.tls("other")) as connection, self.assertRaises((ssl.SSLError, http.client.RemoteDisconnected)):
            connection.request("GET", "/family/v1/synthesize")
            connection.getresponse()
        self.assertEqual((404, {"code": "not-found"}), self.send(self.request(), "/operator/pack/threads"))
        self.assertEqual([], self.model.requests)

    def test_replay_survives_restart_and_keeps_model_call_unique(self):
        request = self.request()
        self.assertEqual(200, self.send(request)[0])
        self.assertEqual((409, {"code": "replay"}), self.send(request))
        self.restart()
        self.assertEqual((409, {"code": "replay"}), self.send(request))
        self.assertEqual(1, len(self.model.requests))

    def test_live_revocation_withholds_result_and_service_run_is_not_agent_owned(self):
        transport = {}
        request = self.request()
        self.model.release.clear()
        sender = threading.Thread(target=lambda: transport.update(result=self.send(request)), daemon=True)
        sender.start()
        try:
            self.assertTrue(self.model.entered.wait(5))
            self.assertEqual((409, {"code": "replay"}), self.send(request))
            runs = json.loads((self.gateway.dir / "control" / "runs.json").read_text())
            execution = next(iter(runs))
            status, _ = uds(self.gateway.socket, "/v1/chat/completions",
                            {"model": "local", "messages": []}, headers={"X-Herd-Execution": execution})
            self.assertEqual(403, status)
            self.set_policy([])
        finally:
            self.model.release.set()
            sender.join(10)
        self.assertEqual((403, {"code": "scope-denied"}), transport["result"])
        self.assertEqual(1, len(self.model.requests))

    def test_queued_family_request_checks_revocation_before_model_dispatch(self):
        config = json.loads(self.runtime.read_text())
        config["principals"][0]["uid"] = 62004 if os.getuid() != 62004 else 62009
        baseline = json.loads((ROOT / "config/runtime.example.json").read_text())
        operator = next(p for p in baseline["principals"] if p["name"] == "suricata")
        config["principals"].append({**operator, "uid": os.getuid()})
        self.runtime.write_text(json.dumps(config))
        self.restart()
        status, body = uds(self.gateway.socket, "/runs", {"eventId": "fixture-blocking-inference"})
        self.assertEqual(200, status, body)
        run_id = json.loads(body)["executionId"]
        self.model.release.clear()
        with ThreadPoolExecutor(max_workers=2) as clients:
            other = clients.submit(uds, self.gateway.socket, "/v1/chat/completions",
                {"model": "local", "messages": [{"role": "user", "content": "Synthetic queue occupant"}]},
                {"X-Herd-Execution": run_id})
            try:
                self.assertTrue(self.model.entered.wait(5))
                family = clients.submit(self.send, self.request())
                runs_file = self.gateway.dir / "control" / "runs.json"
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline:
                    runs = json.loads(runs_file.read_text())
                    if any(run["principal"] == "domusmind-family" and run["iterations"] == 1 for run in runs.values()):
                        break
                    time.sleep(.025)
                else:
                    self.fail("Family inference did not get as far as admission")
                self.set_policy([])
            finally:
                self.model.release.set()
            self.assertEqual(200, other.result(timeout=5)[0])
            self.assertEqual((403, {"code": "scope-denied"}), family.result(timeout=5))
        self.assertEqual(1, len(self.model.requests))

    def test_provider_failure_and_invalid_selection_never_return_evidence(self):
        self.assertEqual((503, {"code": "provider-unavailable"}),
                         self.send(self.request(status="unavailable", rows=[])))
        self.assertEqual([], self.model.requests)
        self.model.status = 503
        self.assertEqual((503, {"code": "provider-unavailable"}), self.send(self.request()))
        self.assertEqual(1, len(self.model.requests))
        self.model.status = 200
        self.model.selection = "[3]"
        self.assertEqual((503, {"code": "provider-unavailable"}), self.send(self.request()))
        self.assertEqual(2, len(self.model.requests))
        self.model.selection = "[1]"
        self.model.model_override = "unexpected-model"
        self.assertEqual((503, {"code": "provider-unavailable"}), self.send(self.request()))
        self.assertEqual(3, len(self.model.requests))

    def test_list_selection_and_invalid_requests(self):
        self.model.selection = "[2]"
        status, response = self.send(self.request(operation="lists", date=None, timeZone=None, status="incomplete",
            rows=[{"title": "Leche", "parent": "Compra", "checked": True},
                  {"title": "Pan", "parent": "Compra", "checked": False}]))
        self.assertEqual(200, status)
        self.assertEqual("incomplete", response["status"])
        self.assertIn("• Compra: [ ] Pan", response["text"])
        self.assertNotIn("Leche", response["text"])
        self.assertEqual((400, {"code": "invalid-request"}), self.send(self.request(question="")))
        self.assertEqual((400, {"code": "invalid-request"}), self.send(self.request(tools=[])))
        self.assertEqual((400, {"code": "invalid-request"}),
                         self.send(self.request(issuedAt="2020-01-01T00:00:00Z")))
        self.assertEqual((413, {"code": "request-too-large"}), self.send(self.request(question="a" * 17000)))
        self.assertEqual(1, len(self.model.requests))


if __name__ == "__main__":
    if "--real-model" in sys.argv or "--consumer" in sys.argv:
        parser = argparse.ArgumentParser(description="Run one synthetic process-to-process request.")
        parser.add_argument("--real-model", action="store_true")
        parser.add_argument("--consumer", nargs=argparse.REMAINDER)
        args = parser.parse_args()
        FamilyChannelIntegration.real_model = args.real_model
        FamilyChannelIntegration.consumer = args.consumer
        suite = unittest.TestSuite([FamilyChannelIntegration("test_external_process_gets_grounded_specialist_reply")])
        sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    unittest.main()
