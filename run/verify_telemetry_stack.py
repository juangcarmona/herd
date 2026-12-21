#!/usr/bin/env python3
"""Bounded live stack qualification with a temporary gateway and fake inference.

Writes synthetic operational telemetry only. No real model, service replacement,
remote command, household source or production gateway state is used.
"""
import argparse
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
NODES = ("bastion", "node-home", "node-almorox", "edge-hub")


class FakeInference(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        payload = json.dumps({"id": "chatcmpl-fixture", "object": "chat.completion", "created": int(time.time()),
                              "model": "synthetic", "choices": [{"index": 0, "finish_reason": "stop",
                              "message": {"role": "assistant", "content": "synthetic result"}}],
                              "usage": {"prompt_tokens": 11, "completion_tokens": 5, "total_tokens": 16}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class UnixConnection(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost", timeout=10)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


def wait_for(check, seconds=60):
    deadline = time.monotonic() + seconds
    while True:
        try:
            value = check()
            if value:
                return value
        except (OSError, KeyError, ValueError, http.client.HTTPException):
            pass
        if time.monotonic() >= deadline:
            raise RuntimeError("Qualification deadline exceeded")
        time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credential-file", type=Path, required=True)
    parser.add_argument("--grafana-url", default="http://192.168.0.2:3000")
    parser.add_argument("--otlp-endpoint", default="http://172.29.0.1:4318")
    parser.add_argument("--temporary-base", type=Path, required=True)
    args = parser.parse_args()
    fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeInference)
    threading.Thread(target=fake.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory(prefix="ht-", dir=args.temporary_base) as temporary:
            directory = Path(temporary)
            path = str(directory / "g.sock")
            if len(path) > 100:
                raise ValueError("Temporary socket path exceeds the runtime limit")
            agents = directory / "agents/suricata"
            agents.mkdir(parents=True)
            capabilities = ["telemetry.metrics.read", "telemetry.logs.read", "telemetry.traces.read"]
            manifest = dict(apiVersion="herd/v1", name="suricata", instructions="instructions.md", inferenceProfile="local",
                            nodes=NODES, requestedCapabilities=capabilities, budgets=dict(maxToolCalls=12, maxRunsPerHour=12))
            (agents / "agent.json").write_text(json.dumps(manifest))
            (agents / "instructions.md").write_text("Use synthetic qualification evidence only.\n")
            grants = [dict(capability=capabilities[0], node=n, resource="resources") for n in NODES]
            grants += [dict(capability=c, node="bastion", resource="herd-control-plane") for c in capabilities[1:]]
            config = dict(socketPath=path, stateDirectory=str(directory / "state"), agentsDirectory=str(directory / "agents"),
                          collectorDirectory=str(ROOT / "src/collector"),
                          inferenceProfiles=dict(local=dict(provider="OpenAICompatible", endpoint=f"http://127.0.0.1:{fake.server_port}/v1", model="synthetic")),
                          principals=[dict(uid=os.getuid(), name="suricata", kind="agent", nodes=NODES, grants=grants)],
                          telemetryQuery=dict(endpoint=args.grafana_url, credentialFile=str(args.credential_file.resolve()), services=["herd-control-plane"]))
            config_path = directory / "runtime.json"
            config_path.write_text(json.dumps(config))
            config_path.chmod(0o600)
            env = {**os.environ, "HERD_RUNTIME_CONFIG": str(config_path), "HERD_OTLP_LOGS": "1",
                   "OTEL_EXPORTER_OTLP_ENDPOINT": args.otlp_endpoint, "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
                   "OTEL_RESOURCE_ATTRIBUTES": "host.name=bastion,node=bastion,service.namespace=herd,deployment.environment.name=test",
                   "OTEL_METRIC_EXPORT_INTERVAL": "1000", "OTEL_BSP_SCHEDULE_DELAY": "1000", "OTEL_BLRP_SCHEDULE_DELAY": "1000"}
            env.pop("HERD_OPERATOR_HOST", None)
            env.pop("HERD_AGENT_CATALOG", None)
            for signal in ("TRACES", "METRICS", "LOGS"):
                env[f"OTEL_EXPORTER_OTLP_{signal}_ENDPOINT"] = args.otlp_endpoint.rstrip("/") + "/v1/" + signal.lower()
                env[f"OTEL_EXPORTER_OTLP_{signal}_PROTOCOL"] = "http/protobuf"
                env[f"OTEL_EXPORTER_OTLP_{signal}_HEADERS"] = ""
            env["OTEL_EXPORTER_OTLP_HEADERS"] = ""

            def request(method, route, payload=None, execution=None):
                connection = UnixConnection(path)
                headers = {"Content-Type": "application/json"}
                if execution:
                    headers["X-Herd-Execution"] = execution
                connection.request(method, route, None if payload is None else json.dumps(payload), headers)
                response = connection.getresponse()
                body = response.read(50000)
                connection.close()
                if response.status >= 300:
                    raise RuntimeError(f"Gateway returned HTTP {response.status} for {route}")
                return json.loads(body) if body else None

            def read(ticket, capability, node, resource, arguments):
                result = request("POST", "/capabilities", dict(executionId=ticket["executionId"], capability=capability,
                    node=node, resource=resource, arguments=arguments, correlationId="smoke", idempotencyKey="smoke-" + uuid.uuid4().hex,
                    deadline=ticket["deadline"], evidence=[]))
                if result["status"] != "Executed":
                    raise RuntimeError("Capability qualification failed: " + result["code"])
                return result["data"]["evidence"]

            with (directory / "gateway.log").open("w") as log:
                process = subprocess.Popen(["dotnet", str(ROOT / "src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll")],
                                           cwd=directory, env=env, stdout=log, stderr=log)
                try:
                    wait_for(lambda: path if Path(path).exists() else None, 15)
                    ticket = request("POST", "/runs", {"eventId": "stack-smoke-" + uuid.uuid4().hex})
                    report = {"nodes": {}, "fakeInferenceOnly": True}
                    try:
                        request("POST", "/v1/chat/completions", {"model": "local", "messages": [{"role": "user", "content": "synthetic qualification"}]}, ticket["executionId"])
                        samples = request("GET", "/telemetry")["samples"]
                        if not samples or not samples[-1].get("traceId"):
                            raise RuntimeError("Synthetic inference did not create an operational trace")
                        report["syntheticTraceId"] = samples[-1].get("traceId") if samples else None
                        for node in NODES:
                            evidence = read(ticket, capabilities[0], node, "resources", {"lookbackMinutes": 15})
                            if evidence["status"] != "observed":
                                raise RuntimeError("Host metrics are incomplete or stale for " + node)
                            report["nodes"][node] = {"measurements": len(evidence["measurements"]),
                                                    "maximumAgeSeconds": max(v["ageSeconds"] for v in evidence["measurements"])}
                    finally:
                        request("POST", "/runs/" + ticket["executionId"] + "/close")
                    time.sleep(12)
                    lookup = request("POST", "/runs", {"eventId": "stack-lookup-" + uuid.uuid4().hex})
                    try:
                        trace = wait_for(lambda: (v if (v := read(lookup, capabilities[2], "bastion", "herd-control-plane",
                                    {"executionId": ticket["executionId"]}))["status"] == "observed" else None), 20)
                        events = read(lookup, capabilities[1], "bastion", "herd-control-plane", {"lookbackMinutes": 15})
                        report.update(authorizedTraceSpans=len(trace["spans"]), metadataEvents=len(events["records"]))
                        if not events["records"]:
                            raise RuntimeError("No correlated OTLP log metadata arrived")
                    finally:
                        request("POST", "/runs/" + lookup["executionId"] + "/close")
                    token = args.credential_file.read_text().strip()
                    query = urllib.parse.urlencode({"query": 'herd_model_tokens_total{service_name="herd-control-plane"}'})
                    url = args.grafana_url.rstrip("/") + "/api/datasources/proxy/uid/prometheus/api/v1/query?" + query
                    with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": "Bearer " + token}), timeout=5) as response:
                        counters = json.load(response)["data"]["result"]
                    if not any(float(v["value"][1]) == 16 for v in counters):
                        raise RuntimeError("Synthetic token usage did not survive the privacy pipeline")
                    report.update(syntheticTokensObserved=16, verified=True)
                    print(json.dumps(report, indent=2))
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)
    finally:
        fake.shutdown()
        fake.server_close()


if __name__ == "__main__":
    main()
