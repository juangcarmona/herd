#!/usr/bin/env python3
"""Qualify synthetic family intents through an isolated mTLS gateway and the approved local model."""

import argparse
from contextlib import closing, ExitStack
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import ssl
import sys
import tempfile
import time
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from local_tls_fixture import create_local_pki, fingerprint, loopback_port
from test_process_integration import Fixture, ROOT


APPROVED_PROFILE = {
    "endpoint": "http://127.0.0.1:12415/v1", "provider": "OpenAICompatible", "model": "qwen4-ninfer",
}
GOLDEN = json.loads((ROOT / "tests/fixtures/herd-family-intent-v0.1.json").read_text())
CASES = (
    ("christmas_list", "Crea una lista de la compra para Navidad", "shoppingProposed"),
    ("christmas_list_typo", "CVrea una lsita de la comrpa para navbidad", "shoppingProposed"),
    ("explicit_self_plan", "añade ensayo hoy a las20:00 para mí", "agendaProposed"),
    ("ambiguous_hour", "añade que hoy tengo ensayo a las8", "clarify"),
    ("resolved_continuation", "añade que hoy tengo ensayo a las 20:00", "agendaProposed"),
)


def approved_profile(runtime):
    config = json.loads(runtime.read_text())
    profile = config["inferenceProfiles"]["local"]
    if any(profile.get(key) != value for key, value in APPROVED_PROFILE.items()) or profile.get("apiKeyEnvironment") is not None:
        raise ValueError("The installed local profile does not match the authorized direct NInfer route.")
    manifest = json.loads((Path(config["agentsDirectory"]) / "shepherd/agent.json").read_text())
    if manifest["name"] != "shepherd" or manifest["inferenceProfile"] != "local":
        raise ValueError("The installed Shepherd manifest does not select the local profile.")
    return {**APPROVED_PROFILE, "timeoutSeconds": profile["timeoutSeconds"]}, manifest["budgets"]


def send(port, tls, request):
    start = time.monotonic()
    with closing(http.client.HTTPSConnection("127.0.0.1", port, context=tls, timeout=16)) as connection:
        connection.request("POST", GOLDEN["endpoint"], json.dumps(request), {"Content-Type": "application/json"})
        response = connection.getresponse()
        payload = json.loads(response.read(16384))
        return response.status, payload, round((time.monotonic() - start) * 1000)


def fresh(request):
    now = dt.datetime.now(dt.timezone.utc)
    return {**request, "issuedAtUtc": now.isoformat(), "expiresAtUtc": (now + dt.timedelta(seconds=45)).isoformat()}


def matches(payload, expected):
    if expected != "shoppingProposed":
        return all(payload.get(key) == value for key, value in GOLDEN[expected].items() if key != "turnId")
    proposal = payload.get("proposal") or {}
    name = proposal.get("arguments", {}).get("name", "")
    return payload.get("status") == "proposed" and proposal.get("kind") == "shopping.create" and name.casefold() == "navidad"


def completion_metadata(control, turn, payload):
    audit_path = control / "audit.jsonl"
    audit = [json.loads(line) for line in audit_path.read_text().splitlines()] if audit_path.exists() else []
    admitted = [row for row in audit if row["code"] == "family-intent-admitted" and row["correlation"] == uuid.UUID(turn).hex]
    if len(admitted) != 1:
        return {"brokerAdmissionCount": len(admitted)}
    execution = admitted[0]["execution"]
    metrics_path = control / "inference-metrics.json"
    samples = json.loads(metrics_path.read_text()) if metrics_path.exists() else []
    sample = next((row for row in samples if row["executionId"] == execution), {})
    return {
        "brokerAdmissionCount": len(admitted),
        "providerStatus": sample.get("status"),
        # A proposed or clarify result is reachable only after the actual completion passes the stop check.
        "finishReason": "stop" if payload.get("status") in ("proposed", "clarify") else None,
        "finishReasonEvidence": "validated-by-planner" if payload.get("status") in ("proposed", "clarify") else None,
        "inputTokens": sample.get("inputTokens"), "outputTokens": sample.get("outputTokens"),
        "attempts": sample.get("attempts"), "brokerDurationMs": sample.get("durationMilliseconds"),
    }


def qualify(runtime, passes):
    profile, budgets = approved_profile(runtime)
    with ExitStack() as stack:
        pki = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="herd-intent-live-", dir="/tmp")))
        create_local_pki(pki, ["fixture-consumer"])
        port = loopback_port()
        request = GOLDEN["request"]
        policy = pki / "policy.json"
        policy.write_text(json.dumps({"grants": [{"certificateSha256": fingerprint(pki / "fixture-consumer.pem"),
                           "householdId": request["householdId"], "audience": request["audience"], "purpose": "document-answer"}]}))
        policy.chmod(0o600)

        def configure(config, _, agents):
            config["inferenceProfiles"]["local"] = profile
            config["principals"][0]["grants"] = []
            config["documentAnswers"] = {"listenAddress": "127.0.0.1", "port": port, "enableIntentPlanning": True,
                "certificateFile": str(pki / "server.pem"), "privateKeyFile": str(pki / "server.key"),
                "trustCertificateFile": str(pki / "ca.pem"), "policyFile": str(policy)}
            agent = agents / "shepherd/agent.json"
            manifest = json.loads(agent.read_text())
            manifest.update(requestedCapabilities=["operator.questions.ask"], budgets=budgets)
            agent.write_text(json.dumps(manifest))

        clean = {key: value for key, value in os.environ.items()
                 if not key.startswith(("HERD_", "OTEL_")) and key != "TMPDIR"}
        with patch.dict(os.environ, clean, clear=True):
            gateway = Fixture(identity="shepherd", real=True, configure=configure)
        stack.callback(gateway.close)
        tls = ssl.create_default_context(cafile=str(pki / "ca.pem"))
        tls.load_cert_chain(str(pki / "fixture-consumer.pem"), str(pki / "fixture-consumer.key"))
        results, repeated, prior = [], {}, {}
        token_cap = min(256, budgets.get("maxOutputTokens") or 256)
        for attempt in range(1, passes + 1):
            for name, text, expected in CASES:
                body = fresh({**request, "turnId": str(uuid.uuid4()), "text": text})
                if name == "resolved_continuation":
                    body["allowedIntents"] = ["agenda.create"]
                status, payload, latency = send(port, tls, body)
                meta = completion_metadata(gateway.dir / "control", body["turnId"], payload)
                valid = (status == 200 and payload.get("protocol") == GOLDEN["protocol"]
                         and payload.get("turnId") == body["turnId"] and matches(payload, expected)
                         and meta.get("finishReason") == "stop" and meta.get("attempts") == 1
                         and 0 < (meta.get("outputTokens") or 0) <= token_cap)
                shape = {key: payload.get(key) for key in ("status", "proposal", "clarification", "code")}
                if attempt > 1:
                    repeated[name] = prior[name] == shape
                prior[name] = shape
                results.append({"case": name, "pass": attempt, "turnId": body["turnId"], "http": status,
                                "latencyMs": latency, "matchesExpected": valid, "result": shape, **meta})
                if attempt == 1 and name == "christmas_list":
                    replay_status, replay, _ = send(port, tls, fresh(body))
                    replay_denied = (replay_status, replay) == (409, {"code": "replay"})

        return {"profile": profile, "agent": "shepherd", "isolatedMtls": True, "synthetic": True,
                "maxOutputTokensPerRequest": token_cap, "passes": passes, "replayDenied": replay_denied,
                "repeatability": repeated, "cases": results,
                "passed": all(row["matchesExpected"] for row in results) and all(repeated.values()) and replay_denied}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path, help="Installed family runtime, read for profile and budgets only")
    parser.add_argument("--passes", type=int, choices=[1, 2], default=2)
    args = parser.parse_args()
    report = qualify(args.runtime, args.passes)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(not report["passed"])
