import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import run_command as runner


class CommandRunnerTests(unittest.TestCase):
    def test_role_scopes_and_exact_argv_reject_shells_mutation_and_injection(self):
        invalid = [("hawk", "sh", ["-c", "whoami"]), ("hawk", "ip", ["link", "set", "eth0", "down"]),
                   ("hawk", "ip", ["route", "show", ";", "reboot"]), ("hawk", "df", ["-h"]),
                   ("castor", "ip", ["route", "show"]), ("raven", "ping", ["-c", "1", "192.168.50.1"]),
                   ("castor", "systemctl", ["--user", "restart", "herd.service"]),
                   ("castor", "systemctl", ["--user", "status", "herd.service"]),
                   ("suri", "cat", ["/etc/shadow"]), ("hawk", "whoami", ["&&", "id"]),
                   ("root", "whoami", [])]
        for agent, command, arguments in invalid:
            with self.subTest(agent=agent, command=command, arguments=arguments), patch("run_command.subprocess.run") as run:
                result = runner.execute(agent, command, arguments)
                self.assertEqual(result["status"], "denied")
                self.assertFalse(result["executed"])
                run.assert_not_called()
        self.assertEqual(runner.resolve_command("hawk", "ip", ["route", "show"]), ["ip", "route", "show"])
        self.assertEqual(runner.resolve_command("castor", "df", ["-h"]), ["df", "-h"])
        self.assertEqual(runner.resolve_command("suri", "systemctl", ["--user", "is-active", "example.timer"]),
                         ["systemctl", "--user", "is-active", "example.timer"])

    def test_ping_checks_authorized_network_and_connected_route_and_bounds_count(self):
        targets = [{"id": "home-lan", "cidr": "192.168.50.0/24", "interface": "eth0"}]
        with patch("run_command.load_targets", return_value=targets), patch("run_command.connected_source", return_value="192.168.50.3") as route:
            argv = runner.resolve_command("hawk", "ping", ["-c", "3", "192.168.50.1"], "private.json")
            self.assertEqual(argv, ["ping", "-n", "-c", "3", "-W", "1", "-w", "4", "-I", "eth0", "192.168.50.1"])
            route.assert_called_once_with(targets[0])
            for arguments in (["-c", "999", "192.168.50.1"], ["-c", "1", "8.8.8.8"],
                              ["-c", "1", "192.168.50.255"], ["-c", "1", "example.com"]):
                with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                    runner.resolve_command("hawk", "ping", arguments, "private.json")

    def test_real_exit_code_and_bounded_output_have_private_receipt(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"XDG_STATE_HOME": directory}), patch("run_command.shutil.which", return_value="/usr/bin/ip"), patch("run_command.subprocess.run", return_value=subprocess.CompletedProcess([], 7, "x" * (runner.OUTPUT_LIMIT + 10), "diagnostic error")) as run:
            result = runner.execute("hawk", "ip", ["route", "show"])
            self.assertTrue(result["executed"])
            self.assertEqual(result["exit_code"], 7)
            self.assertTrue(result["output_truncated"])
            self.assertEqual(len(result["stdout"]), runner.OUTPUT_LIMIT)
            self.assertEqual(run.call_args.args[0], ["/usr/bin/ip", "route", "show"])
            self.assertNotIn("shell", run.call_args.kwargs)
            self.assertEqual(run.call_args.kwargs["timeout"], 10)
            path = Path(directory) / "herd" / "commands" / (result["id"] + ".json")
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(json.loads(path.read_text())["exit_code"], 7)

    def test_timeout_keeps_partial_output_and_never_claims_success(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"XDG_STATE_HOME": directory}), patch("run_command.shutil.which", return_value="/usr/bin/ip"), patch("run_command.subprocess.run", side_effect=subprocess.TimeoutExpired("ip", 10, output=b"partial")):
            result = runner.execute("hawk", "ip", ["route", "show"])
        self.assertEqual(result["status"], "timed_out")
        self.assertTrue(result["executed"])
        self.assertIsNone(result["exit_code"])
        self.assertEqual(result["stdout"], "partial")

    def test_missing_audit_storage_prevents_execution(self):
        with patch("run_command.shutil.which", return_value="/usr/bin/ip"), patch("run_command.Path.mkdir", side_effect=PermissionError()), patch("run_command.subprocess.run") as run:
            result = runner.execute("hawk", "ip", ["route", "show"])
        self.assertFalse(result["executed"])
        self.assertEqual(result["status"], "unavailable")
        run.assert_not_called()

    def test_receipt_update_failure_keeps_actual_execution_outcome(self):
        stream = Mock()
        stream.write.side_effect = [None, OSError("audit failed")]
        stream.close.side_effect = OSError("audit close failed")
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"XDG_STATE_HOME": directory}), patch("run_command.shutil.which", return_value="/usr/bin/ip"), patch("run_command.os.open", return_value=123), patch("run_command.os.fdopen", return_value=stream), patch("run_command.subprocess.run", return_value=subprocess.CompletedProcess([], 0, "route data", "")):
            result = runner.execute("hawk", "ip", ["route", "show"])
        self.assertTrue(result["executed"])
        self.assertEqual(result["exit_code"], 0)
        self.assertIn("audit_error", result)
