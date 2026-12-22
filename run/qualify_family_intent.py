#!/usr/bin/env python3
"""Qualify synthetic family intents through an isolated mTLS gateway and the approved local model."""

import argparse
from contextlib import closing, contextmanager, ExitStack
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import signal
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
SHOPPING = json.loads((ROOT / "tests/fixtures/shopping-workflow-contract.json").read_text())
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


def scenarios(shopping):
    for name, text, expected in CASES:
        request = {**GOLDEN["request"], "text": text}
        if name == "resolved_continuation":
            request["allowedIntents"] = ["agenda.create"]
        yield name, request, GOLDEN[expected]
    if shopping:
        for name, fixture in SHOPPING["examples"].items():
            yield name, fixture["request"], fixture["result"]


def matches(payload, expected, turn):
    proposal = expected.get("proposal") or {}
    kind = proposal.get("kind")
    name_key = {"shopping.create": "name", "shopping.add": "listName", "shopping.purchase": "listName"}.get(kind)
    if name_key and isinstance(proposal["arguments"].get(name_key), str):
        name = (payload.get("proposal") or {}).get("arguments", {}).get(name_key)
        if not isinstance(name, str) or name.casefold() != proposal["arguments"][name_key].casefold():
            return False
        expected = {**expected, "proposal": {**proposal, "arguments": {**proposal["arguments"], name_key: name}}}
    return payload == {**expected, "turnId": turn}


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


def write_policy(pki, target):
    grants = [] if target is None else [{"certificateSha256": fingerprint(pki / "fixture-consumer.pem"),
        "householdId": target["householdId"], "audience": target["audience"], "purpose": "document-answer"}]
    temporary = pki / "policy.pending"
    temporary.write_text(json.dumps({"grants": grants}))
    temporary.chmod(0o600)
    temporary.replace(pki / "policy.json")


@contextmanager
def listener(runtime, gateway_path, target, owl=False):
    profile, budgets = approved_profile(runtime)
    with ExitStack() as stack:
        pki = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="herd-intent-live-", dir="/tmp")))
        create_local_pki(pki, ["fixture-consumer"])
        port = loopback_port()
        write_policy(pki, target)

        def configure(config, _, agents):
            config["inferenceProfiles"]["local"] = profile
            config["principals"][0]["grants"] = []
            config["documentAnswers"] = {"listenAddress": "127.0.0.1", "port": port, "enableIntentPlanning": True,
                "enableOwlCoordination": owl,
                "certificateFile": str(pki / "server.pem"), "privateKeyFile": str(pki / "server.key"),
                "trustCertificateFile": str(pki / "ca.pem"), "policyFile": str(pki / "policy.json")}
            agent = agents / "shepherd/agent.json"
            manifest = json.loads(agent.read_text())
            manifest.update(requestedCapabilities=["operator.questions.ask"], budgets=budgets)
            agent.write_text(json.dumps(manifest))

        clean = {key: value for key, value in os.environ.items()
                 if not key.startswith(("HERD_", "OTEL_")) and key != "TMPDIR"}
        with patch.dict(os.environ, clean, clear=True):
            gateway = Fixture(identity="shepherd", real=True, configure=configure, gateway=gateway_path)
        stack.callback(gateway.close)
        yield port, pki, gateway, profile, budgets


def qualify(runtime, passes, shopping=False, gateway_path=None, only=None):
    with listener(runtime, gateway_path, GOLDEN["request"]) as (port, pki, gateway, profile, budgets):
        tls = ssl.create_default_context(cafile=str(pki / "ca.pem"))
        tls.load_cert_chain(str(pki / "fixture-consumer.pem"), str(pki / "fixture-consumer.key"))
        results, repeated, prior = [], {}, {}
        token_cap = min(256, budgets.get("maxOutputTokens") or 256)
        cases = tuple(case for case in scenarios(shopping) if only is None or case[0] == only)
        if not cases:
            raise ValueError(f"No qualification case named {only}.")
        for attempt in range(1, passes + 1):
            for name, request, expected in cases:
                body = fresh({**request, "turnId": str(uuid.uuid4())})
                status, payload, latency = send(port, tls, body)
                meta = completion_metadata(gateway.dir / "control", body["turnId"], payload)
                valid = (status == 200 and matches(payload, expected, body["turnId"])
                         and meta.get("finishReason") == "stop" and meta.get("attempts") == 1
                         and 0 < (meta.get("outputTokens") or 0) <= token_cap)
                shape = {key: payload.get(key) for key in ("status", "proposal", "clarification", "code")}
                if attempt > 1:
                    repeated[name] = prior[name] == shape
                prior[name] = shape
                results.append({"case": name, "pass": attempt, "turnId": body["turnId"], "http": status,
                                "latencyMs": latency, "matchesExpected": valid, "result": shape, **meta})
                if attempt == 1 and name == cases[0][0]:
                    replay_status, replay, _ = send(port, tls, fresh(body))
                    replay_denied = (replay_status, replay) == (409, {"code": "replay"})

        return {"profile": profile, "agent": "shepherd", "isolatedMtls": True, "synthetic": True,
                "maxOutputTokensPerRequest": token_cap, "passes": passes, "replayDenied": replay_denied,
                "repeatability": repeated, "cases": results,
                "passed": all(row["matchesExpected"] for row in results) and all(repeated.values()) and replay_denied}


def serve(runtime, gateway_path, exchange, seconds, owl=False):
    if exchange.stat().st_mode & 0o077 or exchange.stat().st_uid != os.getuid():
        raise ValueError("Use a private exchange directory owned by the current user.")
    requested, registered, result = (exchange / name for name in ("requested.json", "registered", "result.json"))
    if any(path.exists() for path in (requested, registered, result)):
        raise ValueError("Use a fresh exchange directory for each connected test.")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    protocol, operation = ("herd-owl-context/1", "owl-turn") if owl else (SHOPPING["protocol"], "plan-intent")
    path = "/family/v1/owl/turn" if owl else SHOPPING["endpoint"]
    with listener(runtime, gateway_path, None, owl=owl) as (port, pki, gateway, _, _):
        print(json.dumps({"url": f"https://127.0.0.1:{port}{path}", "ca": str(pki / "ca.pem"),
                          "certificate": str(pki / "fixture-consumer.pem"), "key": str(pki / "fixture-consumer.key"),
                          "runtimeConfig": gateway.env["HERD_RUNTIME_CONFIG"]}), flush=True)
        deadline = time.monotonic() + seconds
        enrolled = False
        while time.monotonic() < deadline and gateway.process.poll() is None:
            if not enrolled and requested.exists():
                target = json.loads(requested.read_text())
                if target["protocol"] != protocol or target["operation"] != operation or \
                        target["audienceKind"] != "telegram-group" or any(
                            uuid.UUID(target[key]).int == 0 for key in ("householdId", "audienceId")):
                    raise ValueError("An exact synthetic planner enrollment is required.")
                write_policy(pki, {"householdId": target["householdId"],
                                   "audience": {"kind": target["audienceKind"], "id": target["audienceId"]}})
                registered.touch(mode=0o600, exist_ok=False)
                enrolled = True
            if enrolled and result.exists():
                return
            time.sleep(0.25)
        raise TimeoutError("Connected Shopping fixture ended without a DomusMind test result.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path, help="Installed family runtime, read for profile and budgets only")
    parser.add_argument("--passes", type=int, choices=[1, 2], default=2)
    parser.add_argument("--shopping", action="store_true", help="Include the v0.2 Shopping workflow cases")
    parser.add_argument("--gateway", type=Path, help="Use this exact published Herd.ControlPlane.dll")
    parser.add_argument("--only", help="Run only the named synthetic case")
    parser.add_argument("--owl", action="store_true", help="Enable Owl coordination on the isolated listener")
    parser.add_argument("--exchange", type=Path, help="Private DomusMind test exchange for a synthetic enrollment")
    parser.add_argument("--serve-seconds", type=int, help="Keep the isolated loopback fixture running for 1 to 900 seconds")
    args = parser.parse_args()
    if args.serve_seconds is not None:
        if not 1 <= args.serve_seconds <= 900 or args.gateway is None or args.exchange is None:
            parser.error("--serve-seconds requires 1 to 900 seconds, --gateway and --exchange")
        serve(args.runtime, args.gateway.resolve(strict=True), args.exchange, args.serve_seconds, owl=args.owl)
    else:
        gateway_path = args.gateway.resolve(strict=True) if args.gateway else None
        report = qualify(args.runtime, args.passes, args.shopping, gateway_path, args.only)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        sys.exit(not report["passed"])
