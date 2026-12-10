import unittest

from snapshot import capacity_alerts, probe_alerts


class CapacityAlertTests(unittest.TestCase):
    def filesystem(self, disk_used, inode_used):
        return {"path": "/test", "bytes_total": 100, "bytes_available": 100 - disk_used,
                "inodes_total": 100, "inodes_available": 100 - inode_used}

    def test_thresholds_and_unavailable_mount(self):
        self.assertEqual(capacity_alerts([self.filesystem(79, 74)]), [])
        self.assertEqual([a["severity"] for a in capacity_alerts([self.filesystem(80, 75)])],
                         ["warning", "warning"])
        self.assertEqual([a["severity"] for a in capacity_alerts([self.filesystem(90, 90)])],
                         ["critical", "critical"])
        self.assertEqual(capacity_alerts([{"path": "/missing", "status": "not_mounted"}]), [])

    def test_failed_probes_are_reported(self):
        snapshot = {"filesystems": [{"path": "/missing", "status": "not_mounted"}],
                    "gpu": {"status": "ok"}, "containers": {"status": "unavailable"},
                    "runner_services": {"status": "ok"}}
        self.assertEqual([a["resource"] for a in probe_alerts(snapshot)], ["filesystem", "containers"])


if __name__ == "__main__":
    unittest.main()
