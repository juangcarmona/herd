import json
import subprocess
import unittest
from unittest.mock import patch

import network_snapshot


class NetworkSnapshotTests(unittest.TestCase):
    def test_uses_only_fixed_passive_probes_and_preserves_neighbor_state(self):
        value = [{"dst": "192.0.2.1", "state": ["STALE"], "password": "synthetic"}]
        with patch("network_snapshot.subprocess.run", return_value=subprocess.CompletedProcess([], 0, json.dumps(value))) as run:
            snapshot = network_snapshot.collect()
        self.assertEqual([call.args[0] for call in run.call_args_list], [
            ["ip", "-j", "address", "show"], ["ip", "-j", "route", "show"], ["ip", "-j", "neigh", "show"]])
        for call in run.call_args_list:
            self.assertEqual(call.kwargs["timeout"], 5)
            self.assertNotIn("shell", call.kwargs)
        self.assertEqual(snapshot["neighbors"]["entries"], [{"dst": "192.0.2.1", "state": ["STALE"]}])
        self.assertFalse(snapshot["coverage"]["management_authority"])
        self.assertEqual(snapshot["coverage"]["vpn_health"], "unknown")

    def test_unavailable_probe_does_not_claim_empty_healthy_network(self):
        for failure in (FileNotFoundError(), subprocess.TimeoutExpired("ip", 5)):
            with self.subTest(failure=failure), patch("network_snapshot.subprocess.run", side_effect=failure):
                result = network_snapshot.collect()
            self.assertTrue(all(result[name]["status"] == "unavailable" for name in network_snapshot.PROBES))

    def test_rejects_malformed_or_oversized_results_and_marks_truncation(self):
        for value in ("invalid", "{}", "[null]", " " * (network_snapshot.MAX_OUTPUT + 1)):
            with self.subTest(value=value[:10]), patch("network_snapshot.subprocess.run", return_value=subprocess.CompletedProcess([], 0, value)):
                self.assertEqual(network_snapshot.probe(["ip"], ("dst",))["status"], "unavailable")
        with patch("network_snapshot.subprocess.run", return_value=subprocess.CompletedProcess([], 0, json.dumps([{}] * 129))):
            result = network_snapshot.probe(["ip"], ("dst",))
        self.assertTrue(result["truncated"])
        self.assertEqual(len(result["entries"]), 128)
