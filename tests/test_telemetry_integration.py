"""The real isolated MAF invokes the typed telemetry tool against an owned source."""
import http.server
import json
import threading
import time
import unittest
import urllib.parse

from test_process_integration import Fixture, Model


class TelemetryIntegration(unittest.TestCase):
    def test_isolated_maf_reads_fixed_node_profile_without_source_credentials(self):
        received = []
        credential = "glsa_fake_fixture_only_1234567890"

        class Backend(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                received.append((self.path, self.headers.get("Authorization")))
                expression = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)["query"][0]
                if self.headers.get("Authorization") != "Bearer " + credential or 'node="node-almo"' not in expression:
                    self.send_response(403)
                    self.end_headers()
                    return
                names = ["node_memory_MemAvailable_bytes", "node_memory_MemTotal_bytes", "node_filesystem_avail_bytes",
                         "node_filesystem_size_bytes", "node_load1", "cpu_utilization_percent"]
                rows = []
                for name in names:
                    for reading, value in [(name, 10), (name + ".observed", time.time())]:
                        rows.append(dict(metric=dict(node="node-almo", reading=reading), value=[time.time(), str(value)]))
                raw = json.dumps(dict(status="success", data=dict(resultType="vector", result=rows))).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Backend)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def configure(config, directory, agents):
            private = directory / "credentials"
            private.mkdir(mode=0o700)
            token = private / "grafana.token"
            token.write_text(credential)
            token.chmod(0o600)
            config["telemetryQuery"] = dict(endpoint=f"http://127.0.0.1:{server.server_port}", credentialFile=str(token), services=["herd-control-plane"])
            principal = config["principals"][0]
            if "node-almorox" not in principal["nodes"]:
                principal["nodes"].append("node-almorox")
            principal["grants"].append(dict(capability="telemetry.metrics.read", node="node-almorox", resource="resources"))
            path = agents / "suricata/agent.json"
            definition = json.loads(path.read_text())
            definition["requestedCapabilities"].append("telemetry.metrics.read")
            if "node-almorox" not in definition["nodes"]:
                definition["nodes"].append("node-almorox")
            path.write_text(json.dumps(definition))

        prior = Model.mode
        Model.mode = "telemetry"
        Model.telemetry_requests = []
        fixture = None
        try:
            fixture = Fixture(configure=configure)
            result = fixture.host(extra=["--prompt", "Read Almorox machine resources"], isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(1, len(received))
            tool = next(t["function"] for t in Model.telemetry_requests[0]["tools"] if t["function"]["name"] == "ReadNodeTelemetry")
            self.assertEqual({"node", "lookbackMinutes"}, set(tool["parameters"]["properties"]))
            evidence = next(json.loads(m["content"]) for m in Model.telemetry_requests[-1]["messages"] if m["role"] == "tool")
            self.assertEqual("Executed", evidence["status"])
            self.assertEqual("node-almorox", evidence["data"]["node"])
            self.assertEqual(6, len(evidence["data"]["evidence"]["measurements"]))
            self.assertNotIn(credential, json.dumps(Model.telemetry_requests))
        finally:
            Model.mode = prior
            if fixture:
                fixture.close()
