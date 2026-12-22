#!/usr/bin/env python3
"""Exercise Owl and its specialists through an isolated published mTLS listener."""

import argparse
from contextlib import closing
import datetime as dt
import http.client
import json
from pathlib import Path
import ssl
import time
import uuid

from qualify_family_intent import ROOT, listener

GOLDEN = json.loads((ROOT / "tests/fixtures/owl-context-contract.json").read_text())
BASE = GOLDEN["examples"]["create"]["request"]


def qualify(runtime, gateway_path):
    with listener(runtime, gateway_path, BASE, owl=True) as (port, pki, gateway, profile, _):
        tls = ssl.create_default_context(cafile=str(pki / "ca.pem"))
        tls.load_cert_chain(str(pki / "fixture-consumer.pem"), str(pki / "fixture-consumer.key"))
        cases = []
        turn_results = []

        def send(path, fields):
            now = dt.datetime.now(dt.timezone.utc)
            body = {key: BASE[key] for key in ("protocol", "householdId", "audience", "actorId")}
            body.update(requestId=str(uuid.uuid4()), issuedAtUtc=now.isoformat(),
                        expiresAtUtc=(now + dt.timedelta(seconds=45)).isoformat(), **fields)
            with closing(http.client.HTTPSConnection("127.0.0.1", port, context=tls, timeout=16)) as connection:
                connection.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
                response = connection.getresponse()
                content = json.loads(response.read(16384))
            assert response.status == 200 and content["protocol"] == BASE["protocol"], (response.status, content)
            return body, content

        def turn(name, text, status, kind=None, animal=None, target=None, **fields):
            start = time.monotonic()
            body, result = send(GOLDEN["turnRoute"], {"text": text, "householdDate": BASE["householdDate"],
                                                    "allowedIntents": BASE["allowedIntents"], **fields})
            assert result["turnId"] == body["requestId"] and result["status"] == status, (name, result)
            assert result["coordinator"]["animal"] == "owl" and result["coordinator"]["parentExecutionId"] is None
            if animal:
                child = result["specialist"]
                assert child["animal"] == animal and child["parentExecutionId"] == result["coordinator"]["executionId"]
                assert child["executionId"] != child["parentExecutionId"]
            if kind:
                assert result["proposal"]["kind"] == kind, (name, result)
            if target:
                assert result["target"]["resourceId"] == target["id"], (name, result)
            cases.append({"case":name, "latencyMs":round((time.monotonic() - start) * 1000), "result":result})
            turn_results.append(result)
            return result

        def ack(result, resource=None, outcome="applied", receipt=None):
            data = {"turnId": result["turnId"], "receiptId": receipt or str(uuid.uuid4()), "outcome":outcome,"resource":resource}
            _, response = send(GOLDEN["ackRoute"], data)
            assert response["status"] == "recorded"
            return response

        established = {"id":str(uuid.uuid4()), "name":"Despensa"}
        cold = turn("resume-preexisting", "Volvamos a Despensa", "resumed")
        assert cold["lookupListName"] == established["name"] and cold["target"] is None and cold["specialist"] is None
        assert ack(cold, established, "read")["target"]["resourceId"] == established["id"]

        nav = {"id":str(uuid.uuid4()), "name":"Navidad"}
        week = {"id":str(uuid.uuid4()), "name":"Compra semanal"}
        nav_plan = turn("create-navidad", "Crea una lista de la compra para Navidad", "proposed", "shopping.create", "squirrel")
        assert nav_plan["proposal"]["arguments"]["name"].casefold() == "navidad"
        ack(nav_plan, nav)
        add = turn("add-milk", "Añade 2 litros de leche", "proposed", "shopping.add", "squirrel", nav)
        assert add["proposal"]["arguments"]["items"] == [{"name":"leche","quantity":"2 litros","note":None}]
        ack(add, nav)
        week_plan = turn("create-weekly", "Crea una lista llamada Compra semanal", "proposed", "shopping.create", "squirrel")
        assert week_plan["proposal"]["arguments"]["name"].casefold() == "compra semanal"
        weekly = ack(week_plan, week)
        bread = turn("add-bread", "Añade pan", "proposed", "shopping.add", "squirrel", week)
        ack(bread, week)
        agenda = turn("agenda-today", "¿Qué toca hoy?", "proposed", "agenda.read", "rooster",
                      householdDate="2026-12-14", allowedIntents=["agenda.read"])
        assert agenda["proposal"]["arguments"] == {"date":"2026-12-14","scope":"household","byMember":False}
        ack(agenda, outcome="read")
        personal = turn("agenda-explicit-self", "¿Qué tengo yo hoy en mi agenda?", "unsupported", animal="rooster",
                        householdDate="2026-12-14", allowedIntents=["agenda.read"])
        assert personal["proposal"] is None
        resume = turn("resume-navidad", "Volvamos a Navidad", "resumed")
        assert resume["lookupListName"] == "Navidad" and resume["target"] is None
        ack(resume, nav, "read")
        nougat = turn("add-nougat", "Añade turrón", "proposed", "shopping.add", "squirrel", nav)
        ack(nougat, nav)
        eggs = turn("reply-to-weekly", "Añade huevos", "proposed", "shopping.add", "squirrel", week,
                    replyToReceiptId=weekly["receiptId"])
        ack(eggs, week)
        purchase = turn("purchase-milk", "Marca la leche como comprada en la lista Navidad",
                        "proposed", "shopping.purchase", "squirrel")
        assert purchase["proposal"]["arguments"]["purchased"] is True and purchase["target"] is None
        committed = ack(purchase, nav)
        assert ack(purchase, nav, receipt=committed["receiptId"]) == committed
        for target in (nav, week):
            pending = turn("pending-" + target["name"], f"¿Qué falta por comprar en la lista {target['name']}?",
                           "proposed", "shopping.pending", "squirrel")
            assert pending["proposal"]["arguments"]["listName"].casefold() == target["name"].casefold()
            assert pending["target"] is None
            ack(pending, target, "read")
        clock = turn("ambiguous-clock", "Añade que hoy tengo ensayo a las8", "clarify", animal="rooster")
        assert clock["clockChoices"] == ["08:00", "20:00"]

        metrics = {row["executionId"]:row for row in json.loads((gateway.dir / "control/inference-metrics.json").read_text())}
        ledger = [metrics[run["executionId"]] for result in turn_results
                  for run in (result["coordinator"], result["specialist"]) if run is not None]
        assert all(run["attempts"] == 1 and 0 < run["outputTokens"] <= 256 for run in ledger)
        return {"passed":True,"profile":profile,"synthetic":True,"isolatedMtls":True,
                "completions":len(ledger),"outputTokens":[min(r["outputTokens"] for r in ledger),max(r["outputTokens"] for r in ledger)],
                "cases":cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--gateway", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(args.runtime, args.gateway.resolve(strict=True)), ensure_ascii=False, indent=2))
