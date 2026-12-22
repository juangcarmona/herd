"""Private synopsis purpose, bounded output, revision binding and payload privacy."""
from concurrent.futures import ThreadPoolExecutor
import json
import unittest
import uuid

import test_document_answers_integration as documents_fixture

ROUTE = "/family/v1/document-synopsis"


class DocumentSynopsisIntegration(unittest.TestCase):
    enable_synopsis = True
    real_model = False
    consumer = None
    set_policy = documents_fixture.DocumentAnswersIntegration.set_policy
    tls = documents_fixture.DocumentAnswersIntegration.tls
    send = documents_fixture.DocumentAnswersIntegration.send
    restart = documents_fixture.DocumentAnswersIntegration.restart

    def setUp(self):
        documents_fixture.DocumentAnswersIntegration.setUp(self)
        self.worker_grant = {**self.grant, "purpose": "document-synopsis",
                             "audience": {"kind": "document-worker", "id": self.grant["householdId"]}}
        self.set_policy([self.worker_grant])
        self.model.selection = json.dumps({"status": "ready", "text": "Horario del comedor de diciembre de 2026."})

    def request(self, **overrides):
        initial = documents_fixture.DocumentAnswersIntegration.request(self)
        return {key: value for key, value in {
            "protocol": "herd-document-synopsis/1", "requestId": initial["requestId"],
            "issuedAtUtc": initial["issuedAtUtc"], "expiresAtUtc": initial["expiresAtUtc"],
            "householdId": initial["householdId"], "documentId": str(uuid.uuid4()), "fileId": str(uuid.uuid4()),
            "text": "SYNTHETIC_SYNOPSIS_CONTENT_ Horario del comedor escolar: diciembre de 2026.", "pngPages": [],
            **overrides,
        }.items()}

    def test_revision_bound_description_and_no_durable_payload(self):
        request = self.request()
        status, reply = self.send(request, ROUTE)
        self.assertEqual(200, status, reply)
        self.assertEqual(request["fileId"], reply["fileId"])
        self.assertEqual(request["documentId"], reply["documentId"])
        self.assertEqual("ready", reply["status"])
        self.assertLessEqual(len(reply["text"]), 240)
        self.assertEqual(409, self.send(request, ROUTE)[0])
        prompt = self.model.requests[0]
        self.assertEqual("json_schema", prompt["response_format"]["type"])
        self.assertNotIn("tools", prompt)
        for path in (self.gateway.dir / "control").rglob("*"):
            if path.is_file():
                content = path.read_bytes()
                self.assertNotIn(b"SYNTHETIC_SYNOPSIS_CONTENT_", content, str(path))
                self.assertNotIn(reply["text"].encode(), content, str(path))

    def test_answer_grant_does_not_authorize_synopsis_and_households_are_exact(self):
        self.set_policy([self.grant])
        self.assertEqual(403, self.send(self.request(), ROUTE)[0])
        self.assertEqual([], self.model.requests)
        self.set_policy([self.worker_grant])
        self.assertEqual(403, self.send(self.request(householdId=str(uuid.uuid4())), ROUTE)[0])

    def test_revocation_while_inference_runs_suppresses_output(self):
        self.model.release.clear()
        with ThreadPoolExecutor() as pool:
            pending = pool.submit(self.send, self.request(), ROUTE)
            self.assertTrue(self.model.entered.wait(5))
            self.set_policy([])
            self.model.release.set()
            self.assertEqual(403, pending.result()[0])

    def test_invalid_or_unreadable_output_is_not_presented_as_a_synopsis(self):
        self.model.selection = "{invalid"
        self.assertEqual(503, self.send(self.request(), ROUTE)[0])
        self.model.selection = json.dumps({"status": "ready", "text": "x" * 241})
        self.assertEqual(503, self.send(self.request(), ROUTE)[0])
        self.model.selection = json.dumps({"status": "unreadable", "text": None})
        status, result = self.send(self.request(), ROUTE)
        self.assertEqual(200, status, result)
        self.assertIsNone(result["text"])

    def test_provider_outage_is_bounded_and_invalid_input_never_reaches_it(self):
        self.assertEqual(400, self.send(self.request(text=None, pngPages=[]), ROUTE)[0])
        self.assertEqual(400, self.send(self.request(text=None, pngPages=["not-a-png"]), ROUTE)[0])
        self.assertEqual([], self.model.requests)
        self.model.status = 503
        self.assertEqual(503, self.send(self.request(), ROUTE)[0])

    def test_operator_input_budget_returns_a_terminal_size_outcome_without_inference(self):
        status, reply = self.send(self.request(text="a" * 50000), ROUTE)
        self.assertEqual(413, status, reply)
        self.assertEqual([], self.model.requests)

    def test_feature_flag_still_denies_an_enrolled_worker(self):
        path = self.gateway.dir / "runtime.json"
        config = json.loads(path.read_text())
        config["documentAnswers"]["enableSynopsis"] = False
        path.write_text(json.dumps(config))
        self.restart()
        self.assertEqual(403, self.send(self.request(), ROUTE)[0])
        self.assertEqual([], self.model.requests)


if __name__ == "__main__":
    unittest.main()
