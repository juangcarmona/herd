import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import house_observer as observer
import remote_observer


class HouseholdObservationTests(unittest.TestCase):
    def device(self, address="192.168.10.8"):
        return {"id": "mac:aa:bb:cc:dd:ee:ff", "name": "Camera", "kind": "camera", "addresses": [address],
                "site": "home-a", "presence": "responded", "presence_source": "lan", "sources": ["lan_probe"]}

    def test_absence_requires_three_complete_scans_and_return_is_recorded(self):
        device = self.device()
        state = observer.update_state({}, {device["id"]: device}, {}, "2026-12-10T09:00:00+00:00")
        for status in ("unavailable", "partial"):
            state = observer.update_state(state, {}, {"lan": {"status": status}}, "2026-12-10T09:05:00+00:00")
            self.assertEqual(0, state["devices"][device["id"]]["missed_complete_scans"])
        for index in range(3):
            state = observer.update_state(state, {}, {"lan": {"status": "completed"}}, "2026-12-10T09:10:00+00:00")
            self.assertEqual(index + 1, state["devices"][device["id"]]["missed_complete_scans"])
        self.assertEqual("not_recently_seen", state["devices"][device["id"]]["presence"])
        state = observer.update_state(state, {device["id"]: self.device()}, {}, "2026-12-10T09:30:00+00:00")
        self.assertEqual(["first_seen", "not_recently_seen", "seen_again"], [event["type"] for event in state["changes"]])
        self.assertEqual("2026-12-10T09:00:00+00:00", state["devices"][device["id"]]["first_seen"])

    def test_registry_read_does_not_refresh_presence_or_repeat_absence_events(self):
        device = self.device()
        state = observer.update_state({}, {device["id"]: device}, {}, "2026-12-10T09:00:00+00:00")
        for index in range(5):
            registered = self.device()
            registered["presence"] = "registered"
            registered.pop("presence_source")
            state = observer.update_state(state, {device["id"]: registered}, {"lan": {"status": "completed"}}, "2026-12-10T10:00:00+00:00")
        item = state["devices"][device["id"]]
        self.assertEqual("2026-12-10T09:00:00+00:00", item["last_positive_observation_at"])
        self.assertEqual("not_recently_seen", item["presence"])
        self.assertEqual(1, sum(event["type"] == "not_recently_seen" for event in state["changes"]))

    def test_address_change_and_reuse_do_not_merge_different_macs(self):
        first = self.device()
        state = observer.update_state({}, {first["id"]: first}, {}, "2026-12-10T09:00:00+00:00")
        moved = self.device("192.168.10.9")
        second = self.device()
        second["id"] = "mac:aa:bb:cc:dd:ee:00"
        state = observer.update_state(state, {moved["id"]: moved, second["id"]: second}, {}, "2026-12-10T10:00:00+00:00")
        self.assertEqual(2, len(state["devices"]))
        self.assertIn("address_changed", [event["type"] for event in state["changes"]])

    def test_known_only_scan_cannot_count_absence_for_unprobed_devices(self):
        device = self.device()
        state = observer.update_state({}, {device["id"]: device}, {}, "2026-12-10T09:00:00+00:00")
        state = observer.update_state(state, {}, {"lan": {"status": "completed", "probed_addresses": ["192.168.10.99"]}}, "2026-12-10T10:00:00+00:00")
        self.assertEqual(0, state["devices"][device["id"]]["missed_complete_scans"])
        state = observer.update_state(state, {}, {"lan": {"status": "completed", "probed_addresses": device["addresses"]}}, "2026-12-10T10:05:00+00:00")
        self.assertEqual(1, state["devices"][device["id"]]["missed_complete_scans"])

    def test_remote_active_reply_enriches_camera_and_preserves_cached_scan_timestamp(self):
        target = {"id": "remote-lan", "cidr": "192.168.20.0/24", "interface": "eth0"}
        config = {"site": "home-a", "local_target": "lan", "remotes": [
            {"id": "home-host", "site": "home-a"}, {"id": "remote-host", "site": "home-b", "active_target": target}]}
        registry = {"sources": {"home_assistant": {"devices": [{"id": "cam", "name": "Camera", "connections": [["mac", "00:11:22:33:44:55"]]}],
                                                       "entities": [{"device_id": "cam", "entity_id": "camera.one"}]}}}
        scan = {"target": target, "status": "completed", "timestamp_utc": "2026-12-10T09:00:00+00:00",
                "probed_addresses": ["192.168.20.60"], "devices": [{"address": "192.168.20.60", "icmp_reply": True}]}
        remote = {"sources": {"neighbors": [{"dst": "192.168.20.60", "lladdr": "00:11:22:33:44:55", "dev": "eth0"}],
                              "active_lan": {"target": target, "status": "cached", "last_scan": scan}}}
        devices = observer.observations(config, {}, {}, [registry, remote])
        device = devices["mac:00:11:22:33:44:55"]
        self.assertEqual("responded", device["presence"])
        self.assertEqual("camera", device["kind"])
        self.assertEqual("home-b", device["site"])
        self.assertEqual("remote-lan", device["presence_source"])
        state = observer.update_state({}, devices, {"remote-lan": {"status": "cached"}}, "2026-12-10T09:05:00+00:00")
        self.assertEqual("2026-12-10T09:00:00+00:00", state["devices"][device["id"]]["last_positive_observation_at"])

    def test_remote_active_data_without_an_operator_target_is_rejected(self):
        profile = {"hostname": "expected-host", "address": "192.168.10.2", "user": "juan", "home_services": False}
        with patch.object(observer.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps({"hostname": "expected-host", "sources": {"active_lan": {
                "target": {"id": "unapproved", "cidr": "192.168.20.0/24", "interface": "eth0"}}}})
            result = observer.remote_collect(profile)
        self.assertNotIn("active_lan", result["sources"])
        self.assertEqual("invalid_or_unconfigured_scope", result["errors"]["active_lan"])

    def test_pinned_active_profile_sends_no_program_and_accepts_only_matching_scope(self):
        target = {"id": "remote-lan", "cidr": "192.168.20.0/24", "interface": "eth0"}
        profile = {"hostname": "expected-host", "address": "192.168.20.2", "user": "juan", "home_services": False, "active_target": target}
        with patch.object(observer.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps({"hostname": "expected-host", "sources": {"active_lan": {"status": "cached", "target": target}}})
            result = observer.remote_collect(profile)
        self.assertEqual("herd-observe", run.call_args.args[0][-1])
        self.assertEqual("", run.call_args.kwargs["input"])
        self.assertEqual("cached", result["sources"]["active_lan"]["status"])

    def test_sensor_registry_does_not_invent_live_sample_time(self):
        config = {"site": "home-a", "local_target": "lan", "remotes": [{"id": "home-host", "site": "home-a"}]}
        remote = {"sources": {"home_assistant": {
            "devices": [{"id": "sensor", "name": "Bedroom", "identifiers": [["mqtt", "zigbee2mqtt_0x0011223344556677"]]}],
            "entities": [{"device_id": "sensor", "entity_id": "sensor.bedroom_temperature"}], "areas": []},
            "zigbee_cache": {"file_modified_unix": 1234567, "devices": {"0x0011223344556677": {"temperature": 18.5}}}}}
        current = observer.observations(config, {}, {}, [remote])
        item = next(iter(current.values()))
        self.assertEqual("zigbee", item["protocol"])
        self.assertEqual(18.5, item["cached_measurements"]["temperature"])
        self.assertIsNone(item["measurement_observed_at"])
        self.assertEqual("registered", item["presence"])
        state = observer.update_state({}, current, {}, "2026-12-10T09:00:00+00:00")
        self.assertNotIn("last_positive_observation_at", next(iter(state["devices"].values())))

    def test_remote_hostname_mismatch_rejects_all_remote_metadata(self):
        profile = {"hostname": "expected-host", "address": "192.168.10.2", "user": "juan", "home_services": True}
        with patch.object(observer.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps({"hostname": "unexpected-host", "sources": {"secret": "synthetic"}})
            result = observer.remote_collect(profile)
        self.assertEqual({"status": "unavailable", "reason": "hostname_mismatch"}, result)
        argv = run.call_args.args[0]
        self.assertIn("StrictHostKeyChecking=yes", argv)
        self.assertIn("ForwardAgent=no", argv)

    def test_dedicated_identity_is_passed_only_to_ssh_and_never_reported_as_content(self):
        profile = {"hostname": "expected-host", "address": "192.168.10.2", "user": "juan", "home_services": False,
                   "identity_file": "/private/operator/observer-key"}
        with patch.object(observer.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps({"hostname": "expected-host", "sources": {}, "errors": {}})
            result = observer.remote_collect(profile)
        argv = run.call_args.args[0]
        self.assertIn("IdentitiesOnly=yes", argv)
        self.assertEqual("/private/operator/observer-key", argv[argv.index("-i") + 1])
        self.assertNotIn("identity_file", result)

    def test_atomic_persistence_and_private_file_survive_reload(self):
        state = observer.update_state({}, {"one": self.device()}, {}, "2026-12-10T09:00:00+00:00")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "map.json"
            observer.save_state(path, state)
            self.assertEqual(0o600, path.stat().st_mode & 0o777)
            self.assertEqual(state, observer.read_state(path))

    def test_map_pages_expose_all_retained_devices_without_unbounded_tool_output(self):
        state = {"devices": {str(i): {"name": str(i)} for i in range(40)}, "changes": list(range(200))}
        first = observer.map_page(state)
        self.assertEqual(40, first["devices_total"])
        self.assertEqual(32, len(first["devices"]))
        self.assertEqual(32, first["next_offset"])
        self.assertEqual(list(range(180, 200)), first["changes"])
        second = observer.map_page(state, first["next_offset"])
        self.assertEqual(8, len(second["devices"]))
        self.assertIsNone(second["next_offset"])
        self.assertEqual(set(state["devices"]), set(first["devices"]) | set(second["devices"]))
        with self.assertRaises(ValueError):
            observer.map_page(state, -1)

    def test_known_identity_survives_temporary_registry_failure(self):
        known = self.device()
        known.update(identity="registry_reported", manufacturer="Example", model="Camera", sources=["lan_probe", "home_assistant"])
        state = observer.update_state({}, {known["id"]: known}, {}, "2026-12-10T09:00:00+00:00")
        unknown = self.device()
        unknown.update(name="192.168.10.8", kind="unknown", identity="unknown")
        state = observer.update_state(state, {known["id"]: unknown}, {}, "2026-12-10T10:00:00+00:00")
        retained = state["devices"][known["id"]]
        self.assertEqual("Camera", retained["name"])
        self.assertEqual("2026-12-10T09:00:00+00:00", retained["identity_last_observed_at"])
        self.assertEqual("2026-12-10T10:00:00+00:00", retained["last_positive_observation_at"])
        self.assertIn("home_assistant", retained["retained_identity_sources"])

    def test_reachable_neighbor_is_not_invented_as_an_active_response(self):
        config = {"site": "home-a", "local_target": "lan", "remotes": []}
        scan = {"target": {"cidr": "192.168.10.0/24"}, "devices": []}
        local = {"sources": {"neighbors": [{"dst": "192.168.10.8", "lladdr": "aa:bb:cc:dd:ee:ff", "state": ["REACHABLE"]}]}}
        devices = observer.observations(config, scan, local, [])
        self.assertEqual("neighbor_cache", next(iter(devices.values()))["presence"])

    def test_private_host_route_addresses_do_not_promote_docker_or_public_interfaces(self):
        config = {"site": "home-a", "local_target": "lan", "remotes": []}
        local = {"hostname": "bastion", "sources": {"interfaces": [
            {"ifname": "eth0", "address": "00:11:22:33:44:55", "addr_info": [{"family": "inet", "scope": "global", "local": "192.168.10.3"}]},
            {"ifname": "docker0", "address": "00:11:22:33:44:66", "addr_info": [{"family": "inet", "scope": "global", "local": "172.17.0.1"}]},
            {"ifname": "eth1", "address": "00:11:22:33:44:77", "addr_info": [{"family": "inet", "scope": "global", "local": "8.8.8.8"}]}]}}
        devices = observer.observations(config, {}, local, [])
        self.assertEqual(1, len(devices))
        self.assertEqual(["192.168.10.3"], next(iter(devices.values()))["addresses"])

    def test_remote_lan_neighbors_are_visible_but_vpn_neighbors_do_not_change_sites(self):
        config = {"site": "home-a", "local_target": "lan", "remotes": [{"id": "remote-host", "site": "home-b"}]}
        remote = {"hostname": "remote-host", "sources": {
            "interfaces": [{"ifname": "eth0"}, {"ifname": "wg0"}],
            "neighbors": [{"dst": "192.168.20.8", "lladdr": "00:11:22:33:44:55", "dev": "eth0"},
                          {"dst": "10.20.0.1", "lladdr": "00:11:22:33:44:66", "dev": "wg0"}]}}
        devices = observer.observations(config, {}, {}, [remote])
        self.assertEqual(1, len(devices))
        item = next(iter(devices.values()))
        self.assertEqual("home-b", item["site"])
        self.assertEqual("neighbor_cache", item["presence"])
        self.assertEqual(["192.168.20.8"], item["addresses"])

    def test_ssh_endpoint_configuration_rejects_commands_and_public_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target.json"
            target.write_text(json.dumps({"version": 1, "targets": [{"id": "lan", "cidr": "192.168.10.0/24", "interface": "eth0"}]}))
            remote = {"id": "home-host", "hostname": "home-host", "address": "192.168.10.2", "user": "juan", "site": "home-a", "home_services": True}
            config = {"version": 1, "discovery_config": str(target), "local_target": "lan", "site": "home-a", "remotes": [remote]}
            path = root / "observer.json"
            for field, value in (("address", "8.8.8.8"), ("address", "-oProxyCommand=bad"), ("user", "juan;id"), ("command", "anything"), ("jump", "juan@host;bad")):
                invalid = copy.deepcopy(config)
                invalid["remotes"][0][field] = value
                path.write_text(json.dumps(invalid))
                path.chmod(0o600)
                with self.assertRaises(ValueError, msg=field):
                    observer.load_config(path)

    def test_conflicting_registered_and_observed_router_are_kept_separate(self):
        current = self.device()
        current["mac"] = "aa:bb:cc:dd:ee:ff"
        stale = {"id": "mac:00:11:22:33:44:55", "name": "Old router", "presence": "registered", "addresses": [],
                 "registered_address_hints": current["addresses"], "mac": "00:11:22:33:44:55"}
        state = observer.update_state({}, {current["id"]: current, stale["id"]: stale}, {}, "2026-12-10T09:00:00+00:00")
        self.assertEqual(2, len(state["devices"]))
        self.assertEqual("registry_address_mac_mismatch", state["identity_conflicts"][0]["type"])

    def test_zigbee_projection_discards_unrelated_fields(self):
        with patch.object(remote_observer.Path, "stat") as stat, patch.object(remote_observer.Path, "read_text") as read:
            stat.return_value.st_size = 100
            stat.return_value.st_mtime = 123
            read.return_value = json.dumps({"sensor": {"temperature": 20, "password": "synthetic"}})
            result = remote_observer.zigbee_cache()
        self.assertEqual({"temperature": 20}, result["devices"]["sensor"])


if __name__ == "__main__":
    unittest.main()
