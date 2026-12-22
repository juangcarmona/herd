"""Capture all three OTLP signals from an isolated gateway with fake inference."""

import http.server
import json
import os
import queue
import re
import threading
import time
import unittest
from unittest.mock import patch

from test_process_integration import Fixture, uds


class OtlpCapture(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        self.server.exports.put((self.path, self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.send_header("Content-Type", "application/x-protobuf")
        self.send_header("Content-Length", "0")
        self.end_headers()


def string_attribute_prefix(key, value_size):
    # OTLP KeyValue with a string AnyValue. The fixture uses lengths below 128.
    key = key.encode()
    return b"\x0a" + bytes([len(key)]) + key + bytes([0x12, value_size + 2, 0x0a, value_size])


class TelemetryIdentityIntegration(unittest.TestCase):
    def test_gateway_exports_one_identity_and_preserves_privacy(self):
        for configured, expected in ((None, "herd-control-plane"), ("", "herd-control-plane"),
                                     ("herd-family-fixture", "herd-family-fixture")):
            with self.subTest(service_name=configured):
                self.check_exports(configured, expected)

    def check_exports(self, configured, expected):
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), OtlpCapture) as capture:
            capture.exports = queue.Queue()
            threading.Thread(target=capture.serve_forever, daemon=True).start()
            try:
                env = {key: value for key, value in os.environ.items()
                       if not key.startswith("OTEL_") and key not in
                       {"HERD_OPERATOR_HOST", "HERD_AGENT_CATALOG", "TMPDIR"}}
                env.update(HERD_OTLP_LOGS="1", OTEL_EXPORTER_OTLP_PROTOCOL="http/protobuf",
                           OTEL_EXPORTER_OTLP_ENDPOINT=f"http://127.0.0.1:{capture.server_port}",
                           OTEL_BSP_SCHEDULE_DELAY="50", OTEL_BLRP_SCHEDULE_DELAY="50",
                           OTEL_METRIC_EXPORT_INTERVAL="100",
                           OTEL_RESOURCE_ATTRIBUTES="service.name=conflicting-name,host.name=fixture-host,"
                           "node=fixture-node,deployment.environment.name=test")
                if configured is not None:
                    env["OTEL_SERVICE_NAME"] = configured
                with patch.dict(os.environ, env, clear=True):
                    gateway = Fixture()
                try:
                    self.check_gateway_exports(gateway, capture.exports, expected)
                finally:
                    gateway.close()
            finally:
                capture.shutdown()

    def check_gateway_exports(self, gateway, exports, expected):
        status, body = uds(gateway.socket, "/runs", {"eventId": "telemetry-fixture"})
        self.assertEqual(200, status)
        execution = json.loads(body)["executionId"]
        markers = ("private_fixture_prompt", "private_fixture_query")
        status, body = uds(gateway.socket, "/v1/chat/completions?fixture=" + markers[1],
                           {"model": "local", "messages": [{"role": "user", "content": markers[0]}]},
                           {"X-Herd-Execution": execution})
        self.assertEqual(200, status)
        self.assertIn("HERD_OK", body)
        uds(gateway.socket, f"/runs/{execution}/close", {})

        required = {"/v1/logs": (b"metadata-only", execution.encode()),
                    "/v1/traces": (execution.encode(),), "/v1/metrics": (b"herd.model.requests",)}
        instances = set()
        deadline = time.monotonic() + 10
        while required and time.monotonic() < deadline:
            try:
                signal, payload = exports.get(timeout=max(.01, deadline - time.monotonic()))
            except queue.Empty:
                break
            for marker in (*markers, "HERD_OK", "conflicting-name"):
                self.assertNotIn(marker.encode(), payload, signal)
            for key, value in {"service.name": expected, "service.namespace": "herd", "host.name": "fixture-host",
                               "node": "fixture-node", "deployment.environment.name": "test"}.items():
                self.assertIn(string_attribute_prefix(key, len(value)) + value.encode(), payload, signal)
            match = re.search(re.escape(string_attribute_prefix("service.instance.id", 32)) + b"([0-9a-f]{32})", payload)
            self.assertIsNotNone(match, signal)
            instances.add(match[1])
            if signal in required and all(field in payload for field in required[signal]):
                del required[signal]

        self.assertFalse(required, f"Missing correlated OTLP signals: {tuple(required)}")
        self.assertEqual(1, len(instances))
