import errno
import ipaddress
import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import network_discovery as discovery


class NetworkDiscoveryTests(unittest.TestCase):
    target = {"id": "home-lan", "cidr": "192.168.50.0/24", "interface": "eth0"}

    def test_rejects_public_or_oversized_subnets_unknown_fields_and_command_arguments(self):
        invalid = [dict(self.target, cidr="8.8.8.0/24"), dict(self.target, cidr="192.168.0.0/16"),
                   dict(self.target, cidr="127.0.0.0/24"), dict(self.target, cidr="::1/128"),
                   dict(self.target, interface="eth0; id"), dict(self.target, id="home-lan\n"),
                   dict(self.target, command="whoami")]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            for target in invalid:
                with self.subTest(target=target):
                    path.write_text(json.dumps({"version": 1, "targets": [target]}))
                    with self.assertRaises(ValueError):
                        discovery.load_targets(path)
            path.write_text(json.dumps({"version": 1, "targets": [self.target]}))
            self.assertEqual(discovery.load_targets(path), [self.target])
            path.write_text(json.dumps({"version": 1, "targets": [self.target, self.target]}))
            with self.assertRaises(ValueError):
                discovery.load_targets(path)

    def test_no_probes_when_target_has_only_a_default_route_or_interface_is_down(self):
        for route in [{"dst": "default", "gateway": "192.168.50.1"},
                      {"dst": "192.168.50.0/24", "scope": "link", "prefsrc": "192.168.50.3", "flags": ["linkdown"]}]:
            with self.subTest(route=route), patch("network_discovery.subprocess.run", return_value=subprocess.CompletedProcess([], 0, json.dumps([route]))), patch("network_discovery.probe_host") as probe:
                with self.assertRaises(ValueError):
                    discovery.discover(self.target)
                probe.assert_not_called()

    def test_configured_network_is_confined_to_connected_route(self):
        route = {"dst": "192.168.50.0/24", "scope": "link", "prefsrc": "192.168.50.3"}
        with patch("network_discovery.subprocess.run", return_value=subprocess.CompletedProcess([], 0, json.dumps([route]))) as run:
            self.assertEqual(discovery.connected_source(self.target), "192.168.50.3")
            with self.assertRaises(ValueError):
                discovery.connected_source(dict(self.target, cidr="192.168.51.0/24"))
        self.assertEqual(run.call_args.args[0], ["ip", "-j", "route", "show", "dev", "eth0"])

    def test_probe_uses_fixed_commands_and_ports_without_shell_or_login(self):
        with patch("network_discovery.subprocess.run", return_value=subprocess.CompletedProcess([], 1)) as ping, patch("network_discovery.socket.socket") as socket:
            connection = socket.return_value.__enter__.return_value
            connection.connect_ex.side_effect = [errno.ECONNREFUSED, 0, errno.ETIMEDOUT]
            result = discovery.probe_host("192.168.50.4", "eth0", "192.168.50.3", time.monotonic() + 10)
        self.assertEqual(ping.call_args.args[0], ["ping", "-n", "-c", "1", "-W", "1", "-w", "1", "-I", "eth0", "192.168.50.4"])
        self.assertNotIn("shell", ping.call_args.kwargs)
        self.assertEqual([call.args[0] for call in connection.connect_ex.call_args_list], [
            ("192.168.50.4", 22), ("192.168.50.4", 80), ("192.168.50.4", 443)])
        self.assertEqual(result["status"], "responded")
        self.assertEqual(result["tcp_open_ports"], [80])

    def test_budget_exhaustion_starts_no_probe_and_silence_stays_unknown(self):
        with patch("network_discovery.subprocess.run") as ping:
            result = discovery.probe_host("192.168.50.4", "eth0", "192.168.50.3", time.monotonic() - 1)
        ping.assert_not_called()
        self.assertEqual(result["status"], "not_probed")
        with patch("network_discovery.subprocess.run", return_value=subprocess.CompletedProcess([], 1)), patch("network_discovery.socket.socket") as socket:
            socket.return_value.__enter__.return_value.connect_ex.return_value = errno.ETIMEDOUT
            result = discovery.probe_host("192.168.50.4", "eth0", "192.168.50.3", time.monotonic() + 10)
        self.assertEqual(result["status"], "no_response")

    def test_discovery_separates_responses_from_silence_and_incomplete_probes(self):
        target = dict(self.target, cidr="192.168.50.0/30")
        with patch("network_discovery.connected_source", return_value="192.168.50.1"), patch("network_discovery.probe_host", side_effect=[
            {"address": "192.168.50.1", "status": "responded", "icmp_reply": True},
            {"address": "192.168.50.2", "status": "no_response"}]):
            result = discovery.discover(target)
        self.assertEqual(result["addresses_considered"], 2)
        self.assertEqual(len(result["devices"]), 1)
        self.assertEqual(result["unanswered_count"], 1)
        self.assertIn("Silence does not prove offline", result["coverage"])
