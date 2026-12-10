import json
import fcntl
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import lan_observer as observer


class LightweightLanTests(unittest.TestCase):
    def setUp(self):
        self.grant = {"hostname": "home-host", "target": {"id": "remote-lan", "cidr": "192.168.20.0/24", "interface": "eth0"}}

    def test_icmp_reply_requires_matching_nonce_sequence_type_and_source(self):
        nonce = b"test-nonce-123"
        request = observer.echo_packet(7, nonce)
        self.assertEqual(0, observer.checksum(request))
        reply = struct.pack("!BBHHH", 0, 0, 0, 123, 7) + nonce
        sent = {7: "192.168.20.2"}
        self.assertTrue(observer.matching_reply(reply, "192.168.20.2", sent, nonce))
        self.assertFalse(observer.matching_reply(reply, "192.168.20.3", sent, nonce))
        self.assertFalse(observer.matching_reply(request, "192.168.20.2", sent, nonce))
        self.assertFalse(observer.matching_reply(reply, "192.168.20.2", {8: "192.168.20.2"}, nonce))
        self.assertFalse(observer.matching_reply(reply[:-1], "192.168.20.2", sent, nonce))

    def test_full_and_known_cadence_and_known_limit(self):
        network = observer.validate_grant(self.grant)
        mode, addresses = observer.choose_scan({}, [], network, 2000)
        self.assertEqual("full", mode)
        self.assertEqual(254, len(addresses))
        self.assertNotIn("192.168.20.0", addresses)
        self.assertNotIn("192.168.20.255", addresses)
        previous = {"last_attempt_unix": 2000, "last_full_attempt_unix": 2000,
                    "known_addresses": ["192.168.20.2", "8.8.8.8", "192.168.21.5"]}
        self.assertEqual(("cached", []), observer.choose_scan(previous, [], network, 2299))
        neighbors = [{"dst": "192.168.20.60", "lladdr": "00:11:22:33:44:55"}]
        self.assertEqual(("known", ["192.168.20.2", "192.168.20.60"]), observer.choose_scan(previous, neighbors, network, 2300))
        self.assertEqual("full", observer.choose_scan(previous, [], network, 2900)[0])
        previous["known_addresses"] = [str(address) for address in network.hosts()]
        self.assertEqual(64, len(observer.choose_scan(previous, [], network, 2300)[1]))

    def test_invalid_or_routed_scope_sends_no_packets_and_creates_no_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cache/state.json"
            with patch.object(observer.socket, "gethostname", return_value="home-host"), \
                 patch.object(observer, "connected_source", side_effect=ValueError("Not connected")), \
                 patch.object(observer, "probe") as probe:
                with self.assertRaises(ValueError):
                    observer.active_lan(self.grant, [], path)
                probe.assert_not_called()
                self.assertFalse(path.parent.exists())
        for field, value in (("cidr", "8.8.8.0/24"), ("cidr", "192.168.0.0/16"), ("interface", "wg0")):
            bad = {"hostname": "home-host", "target": {**self.grant["target"], field: value}}
            with self.assertRaises(ValueError):
                observer.validate_grant(bad)

    def test_host_mismatch_refuses_network_before_route_probe(self):
        with patch.object(observer.socket, "gethostname", return_value="other-host"), patch.object(observer, "connected_source") as route:
            with self.assertRaises(ValueError):
                observer.active_lan(self.grant, [])
            route.assert_not_called()

    def test_existing_remote_lock_prevents_overlapping_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            with open(Path(directory) / "observer.lock", "a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with patch.object(observer.socket, "gethostname", return_value="home-host"), \
                     patch.object(observer, "connected_source", return_value="192.168.20.2"), \
                     patch.object(observer, "probe") as probe:
                    result = observer.active_lan(self.grant, [], path)
                self.assertEqual("already_running", result["status"])
                probe.assert_not_called()

    def test_oversized_probe_never_opens_a_socket(self):
        with patch.object(observer.socket, "socket") as connection:
            with self.assertRaises(ValueError):
                observer.probe(["192.168.20.2"] * 255, "192.168.20.2")
            connection.assert_not_called()

    def test_failed_probe_also_enforces_remote_cooldown_without_claiming_replies(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "observer/state.json"
            with patch.object(observer.socket, "gethostname", return_value="home-host"), \
                 patch.object(observer, "connected_source", return_value="192.168.20.2"), \
                 patch.object(observer.time, "time", return_value=2000), \
                 patch.object(observer, "probe", side_effect=PermissionError) as probe:
                first = observer.active_lan(self.grant, [], path)
                second = observer.active_lan(self.grant, [], path)
            self.assertEqual("unavailable", first["status"])
            self.assertEqual("cached", second["status"])
            self.assertNotIn("devices", second)
            self.assertEqual(1, probe.call_count)
            self.assertEqual(0o600, path.stat().st_mode & 0o777)
            self.assertEqual(0o700, path.parent.stat().st_mode & 0o777)

    def test_scoped_success_persists_metrics_then_cache_has_no_new_liveness(self):
        outcome = {"status": "completed", "devices": [{"address": "192.168.20.60", "icmp_reply": True}],
                   "probed_addresses": ["192.168.20.60"], "packets_sent": 1, "elapsed_seconds": 0.8}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "observer/state.json"
            with patch.object(observer.socket, "gethostname", return_value="home-host"), \
                 patch.object(observer, "connected_source", return_value="192.168.20.2"), \
                 patch.object(observer.time, "time", return_value=2000), \
                 patch.object(observer, "probe", return_value=outcome):
                result = observer.active_lan(self.grant, [], path)
                cached = observer.active_lan(self.grant, [], path)
            self.assertEqual("completed", result["status"])
            self.assertEqual(10, result["packets_per_second_limit"])
            self.assertEqual([], result["tcp_ports_probed"])
            self.assertIn("cpu_seconds", result)
            self.assertIn("peak_rss_kib", result)
            self.assertEqual(["192.168.20.60"], json.loads(path.read_text())["known_addresses"])
            self.assertEqual("cached", cached["status"])
            self.assertNotIn("devices", cached)


if __name__ == "__main__":
    unittest.main()
