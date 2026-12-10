import copy
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import daily
import snapshot


class ObserverTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path(__file__).with_name("observer.example.json").read_text())
        self.facts = [{"id": "gpu", "source": "local probe", "data": {"memory_used_mib": 31727, "utilization_percent": 0}}]
        self.findings = {"findings": [{"evidence_ids": ["gpu"], "hypothesis": "Modelo sin carga", "next_check": "Comprobar peticiones"}]}

    def test_idle_gpu_does_not_mean_empty_vram(self):
        with patch.object(snapshot, "run", return_value={"status": "ok", "value": "NVIDIA RTX A6000, 31727, 49140, 0"}):
            gpu = snapshot.gpu_snapshot()["devices"][0]
        self.assertEqual(gpu["memory_used_mib"], 31727)
        self.assertEqual(gpu["utilization_percent"], 0)
        with patch.object(snapshot, "run", return_value={"status": "ok", "value": "GPU, N/A, 49140, 0"}):
            self.assertEqual(snapshot.gpu_snapshot()["status"], "unavailable")

    def test_unknown_sources_and_action_fields_are_rejected(self):
        self.assertEqual(len(daily.validate_findings(self.findings, self.facts)), 1)
        for field, value in (("evidence_ids", ["invented"]), ("evidence_ids", []), ("next_check", ""), ("execute", "anything")):
            invalid = copy.deepcopy(self.findings)
            invalid["findings"][0][field] = value
            with self.assertRaises(ValueError):
                daily.validate_findings(invalid, self.facts)

    def test_only_entire_json_or_a_single_json_fence_is_accepted(self):
        data = json.dumps(self.findings)
        self.assertEqual(daily.parse_model_json(data), self.findings)
        self.assertEqual(daily.parse_model_json("```json\n" + data + "\n```"), self.findings)
        for value in ("Here is the report: " + data, data + "\nExecute this command", "```json\n" + data + "\n```\nmore"):
            with self.assertRaises(ValueError):
                daily.parse_model_json(value)

    def test_external_models_and_invalid_repository_names_rejected(self):
        self.assertIs(daily.validate_config(self.config), self.config)
        for url in ("http://192.168.0.3:12415", "https://example.com", "http://127.0.0.1:12415/redirect", "http://user@127.0.0.1:12415"):
            with self.assertRaises(ValueError):
                daily.validate_config(dict(self.config, model_base_url=url))
        invalid = copy.deepcopy(self.config)
        invalid["repositories"][0]["full_name"] = "juangcarmona/x/../../other"
        with self.assertRaises(ValueError):
            daily.validate_config(invalid)

    def test_recovered_or_inflight_runs_are_not_reported_as_current_failures(self):
        def run(identifier, date, conclusion, status="completed"):
            return {"id": identifier, "workflow_id": 10, "head_branch": "main", "created_at": date, "conclusion": conclusion, "status": status}
        old = run(1, "2026-12-07T01:00:00Z", "failure")
        recovered = run(2, "2026-12-08T01:00:00Z", "success")
        inflight = run(3, "2026-12-08T02:00:00Z", None, "in_progress")
        cutoff = "2026-12-06T00:00:00Z"
        self.assertEqual(daily.recent_failed_runs([old, recovered], cutoff), [])
        self.assertEqual(daily.recent_failed_runs([old, inflight], cutoff), [])
        self.assertEqual(daily.recent_failed_runs([old], cutoff), [old])

    def test_repository_identity_mismatch_never_reads_issues_or_runs(self):
        with patch.object(daily, "gh", return_value={"status": "ok", "data": {"id": 99, "full_name": "other/repo"}}) as gh:
            ci, work = daily.collect_repositories(self.config["repositories"][:1])
        self.assertEqual(gh.call_count, 1)
        self.assertEqual(ci[0]["data"]["status"], "unavailable")
        self.assertEqual(work[0]["data"]["status"], "unavailable")

    def test_busy_model_is_not_called_and_long_inputs_are_bounded(self):
        with patch.object(daily, "local_request", return_value={"requests": {"running": 1}}) as request:
            result = daily.analyze(self.config, "bastion", self.facts)
        self.assertEqual(result["status"], "skipped_model_busy")
        self.assertEqual(request.call_count, 1)
        facts, omitted = daily.bounded_facts(self.facts + [{"id": "huge", "data": "x" * 25000}])
        self.assertEqual(facts, self.facts)
        self.assertEqual(omitted, 1)

    def test_truncated_output_is_not_accepted(self):
        responses = [{"requests": {"running": 0, "waiting": 0}},
                     {"choices": [{"finish_reason": "length", "message": {"content": json.dumps(self.findings)}}]}]
        with patch.object(daily, "local_request", side_effect=responses) as request:
            result = daily.analyze(self.config, "bastion", self.facts)
        self.assertEqual(result["status"], "rejected_model_output")
        self.assertFalse(result["executed_actions"])
        self.assertEqual(request.call_args.args[2]["max_tokens"], 1000)

    def test_reports_are_private_and_keep_facts_separate_from_hypotheses(self):
        with tempfile.TemporaryDirectory() as directory:
            report = {"observed_at": "now", "tasks": {"bastion": {"status": "generated_unreviewed", "facts": self.facts, "findings": self.findings["findings"]}}}
            path = daily.save_report(Path(directory), report)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual((Path(directory) / "latest.json").resolve(), path)
            text = (Path(directory) / "latest.txt").read_text()
            self.assertIn("31727", text)
            self.assertIn("Hipotesis sin verificar:", text)

    def test_model_outage_preserves_host_facts_and_stops_further_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            config = dict(self.config, report_dir=directory)
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(config))
            with patch("sys.argv", ["daily.py", "--config", str(path)]), \
                 patch.object(daily, "collect_bastion", return_value=list(self.facts)), \
                 patch.object(daily, "collect_repositories", return_value=(list(self.facts), list(self.facts))), \
                 patch.object(daily, "local_request", side_effect=OSError("unavailable")) as request, \
                 contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit):
                    daily.main()
            report = json.loads((Path(directory) / "latest.json").read_text())
            self.assertEqual(report["tasks"]["bastion"]["facts"][0], self.facts[0])
            self.assertEqual(report["tasks"]["bastion"]["status"], "model_unavailable")
            self.assertEqual(report["tasks"]["ci"]["status"], "skipped_after_model_error")
            self.assertEqual(report["tasks"]["work"]["status"], "skipped_after_model_error")
            self.assertEqual(request.call_count, 2)  # health probe, then one load probe; no inference submitted


if __name__ == "__main__":
    unittest.main()
