"""Deterministic storage pressure and incident lifecycle checks."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import mock_open, patch

SPEC = importlib.util.spec_from_file_location(
    'maintenance_monitor', Path(__file__).resolve().parents[1] / 'run/maintenance_monitor.py')
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


def snapshot(disk=20, inodes=10, available=500):
    return {'observed_at': 10, 'filesystems': [{
        'path': '/tmp', 'used_percent': disk, 'inode_used_percent': inodes,
        'available_bytes': available, 'available_inodes': 200,
    }]}


class PressureTests(unittest.TestCase):
    def test_sample_reads_counters_without_directory_traversal(self):
        counters = SimpleNamespace(f_blocks=100, f_frsize=1024, f_bfree=20,
                                   f_bavail=10, f_files=1000, f_ffree=100, f_favail=80)
        with patch.object(M.os, 'statvfs', return_value=counters) as statvfs, \
                patch('builtins.open', mock_open(read_data='MemTotal: 100 kB\nMemAvailable: 25 kB\n')), \
                patch.object(M.os, 'getloadavg', return_value=(1, 2, 3)), \
                patch.object(M.time, 'time', return_value=123):
            observed = M.sample(('/tmp', '/tmp'))
        statvfs.assert_called_once_with('/tmp')
        filesystem = observed['filesystems'][0]
        self.assertEqual(123, observed['observed_at'])
        self.assertEqual(102400, filesystem['total_bytes'])
        self.assertEqual(10240, filesystem['available_bytes'])
        self.assertEqual(81920, filesystem['used_bytes'])
        self.assertAlmostEqual(88.888888, filesystem['used_percent'], places=5)
        self.assertEqual(90, filesystem['inode_used_percent'])
        self.assertEqual(80, filesystem['available_inodes'])
        self.assertEqual(25600, observed['host']['memory_available_bytes'])
        self.assertEqual(3, observed['host']['load_15m'])

    def test_disk_and_inode_thresholds_are_distinct_and_inclusive(self):
        self.assertEqual([], M.incidents(snapshot(79.9, 74.9)))
        found = M.incidents(snapshot(80, 90))
        self.assertEqual([('/tmp:disk', 'warning'), ('/tmp:inodes', 'critical')],
                         [(item['key'], item['severity']) for item in found])
        self.assertEqual([10, 10], [item['observed_at'] for item in found])
        self.assertEqual(90, found[1]['used_percent'])

    def test_absolute_free_space_floor_and_missing_inode_metrics(self):
        found = M.incidents(snapshot(20, None, available=20), {
            'disk_min_available_bytes': 100, 'disk_critical_available_bytes': 25})
        self.assertEqual(1, len(found))
        self.assertEqual('critical', found[0]['severity'])
        self.assertEqual('warning', M.incidents(snapshot(20, 10, available=25), {
            'disk_min_available_bytes': 100, 'disk_critical_available_bytes': 25})[0]['severity'])

    def test_invalid_policy_is_rejected(self):
        for policy in ({'disk_warning_percent': -1}, {'disk_warning_percent': float('nan')},
                       {'disk_warning_percent': 95}, {'unknown': 1},
                       {'disk_warning_percent': True}, {'inode_critical_percent': 101},
                       {'disk_critical_available_bytes': 10}):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                M.incidents(snapshot(), policy)

    def test_new_successful_unchanged_escalated_and_recovery(self):
        current = M.incidents(snapshot(inodes=80))
        state, events = M.reconcile(None, current, 100)
        self.assertEqual('new', events[0]['transition'])
        self.assertTrue(events[0]['analysis_eligible'])
        M.mark_analysis(state, ['/tmp:inodes'], True, 110)
        saved = copy.deepcopy(state)
        state, events = M.reconcile(state, current, 5000)
        self.assertEqual([], events)
        self.assertEqual(100, state['active']['/tmp:inodes']['first_seen_at'])
        self.assertEqual(5000, state['active']['/tmp:inodes']['last_seen_at'])
        self.assertEqual(110, saved['active']['/tmp:inodes']['last_attempt_at'])
        state, events = M.reconcile(state, M.incidents(snapshot(inodes=98)), 6000)
        self.assertEqual('escalated', events[0]['transition'])
        state, events = M.reconcile(state, [], 7000)
        self.assertEqual({}, state['active'])
        self.assertEqual('recovered', events[0]['transition'])
        self.assertFalse(events[0]['analysis_eligible'])
        self.assertEqual(10, events[0]['observed_at'])
        self.assertEqual(7000, events[0]['recovered_at'])

    def test_failed_or_interrupted_analysis_waits_for_cooldown(self):
        current = M.incidents(snapshot(inodes=98))
        for failed in (False, True):
            state, _ = M.reconcile(None, current, 100, cooldown_seconds=30)
            if failed:
                M.mark_analysis(state, ['/tmp:inodes'], False, 101, cooldown_seconds=30)
            boundary = 131 if failed else 130
            state, events = M.reconcile(state, current, boundary - 1, cooldown_seconds=30)
            self.assertEqual([], events)
            state, events = M.reconcile(state, current, boundary, cooldown_seconds=30)
            self.assertEqual(['retry'], [item['transition'] for item in events])
            state, events = M.reconcile(state, current, boundary + 1, cooldown_seconds=30)
            self.assertEqual([], events)

    def test_downgrade_updates_observation_without_reanalysis(self):
        state, _ = M.reconcile(None, M.incidents(snapshot(inodes=98)), 100)
        M.mark_analysis(state, ['/tmp:inodes'], True, 101)
        state, events = M.reconcile(state, M.incidents(snapshot(inodes=80)), 102)
        self.assertEqual([], events)
        self.assertEqual('warning', state['active']['/tmp:inodes']['severity'])

    def test_threshold_flaps_notify_escalation_but_defer_model_until_cooldown(self):
        state, events = M.reconcile(None, M.incidents(snapshot(inodes=98)), 100, cooldown_seconds=30)
        self.assertTrue(events[0]['analysis_eligible'])
        M.mark_analysis(state, ['/tmp:inodes'], True, 101, cooldown_seconds=30)
        state, _ = M.reconcile(state, M.incidents(snapshot(inodes=80)), 102, cooldown_seconds=30)
        state, events = M.reconcile(state, M.incidents(snapshot(inodes=98)), 103, cooldown_seconds=30)
        self.assertEqual('escalated', events[0]['transition'])
        self.assertFalse(events[0]['analysis_eligible'])
        self.assertEqual('deferred', state['active']['/tmp:inodes']['analysis_status'])
        self.assertEqual(131, state['active']['/tmp:inodes']['retry_at'])
        state, events = M.reconcile(state, M.incidents(snapshot(inodes=98)), 130, cooldown_seconds=30)
        self.assertEqual([], events)
        state, events = M.reconcile(state, M.incidents(snapshot(inodes=98)), 131, cooldown_seconds=30)
        self.assertEqual('retry', events[0]['transition'])
        self.assertTrue(events[0]['analysis_eligible'])

    def test_recovery_retains_attempt_tombstone_and_healthy_never_retries(self):
        current = M.incidents(snapshot(inodes=98))
        state, _ = M.reconcile(None, current, 100, cooldown_seconds=30)
        M.mark_analysis(state, ['/tmp:inodes'], True, 101, cooldown_seconds=30)
        state, recovered = M.reconcile(state, [], 102, cooldown_seconds=30)
        self.assertEqual(101, state['recent']['/tmp:inodes'])
        self.assertFalse(recovered[0]['analysis_eligible'])
        state, events = M.reconcile(state, current, 103, cooldown_seconds=30)
        self.assertEqual('new', events[0]['transition'])
        self.assertFalse(events[0]['analysis_eligible'])
        state, _ = M.reconcile(state, [], 104, cooldown_seconds=30)
        state, events = M.reconcile(state, [], 140, cooldown_seconds=30)
        self.assertEqual([], events)
        self.assertEqual({}, state['active'])
        state, events = M.reconcile(state, current, 141, cooldown_seconds=30)
        self.assertTrue(events[0]['analysis_eligible'])

    def test_old_state_upgrades_without_resetting_cooldown_and_history_is_bounded(self):
        current = M.incidents(snapshot(inodes=98))
        state, _ = M.reconcile(None, current, 100, cooldown_seconds=30)
        M.mark_analysis(state, ['/tmp:inodes'], True, 101, cooldown_seconds=30)
        del state['recent']
        state, _ = M.reconcile(state, [], 102, cooldown_seconds=30)
        state, events = M.reconcile(state, current, 103, cooldown_seconds=30)
        self.assertFalse(events[0]['analysis_eligible'])
        many = [dict(current[0], key=f'/fixture-{index}:inodes') for index in range(40)]
        state, events = M.reconcile(None, many, 200)
        self.assertEqual(40, len(events))
        self.assertEqual(32, len(state['recent']))
        M.mark_analysis(state, list(state['active']), True, 201)
        self.assertEqual(32, len(state['recent']))

    def test_invalid_state_or_duplicate_incidents_fail_closed(self):
        current = M.incidents(snapshot(inodes=98))
        for prior, active in (({'version': 2, 'active': {}}, current), (None, current * 2)):
            with self.assertRaises(ValueError):
                M.reconcile(prior, active, 100)


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / 'private/state.json'

    def test_atomic_private_roundtrip_and_missing_state(self):
        self.assertEqual({'version': 1, 'active': {}}, M.load_state(self.path))
        state, _ = M.reconcile(None, M.incidents(snapshot(inodes=98)), 100)
        M.save_state(self.path, state)
        self.assertEqual(state, M.load_state(self.path))
        self.assertEqual(0o600, self.path.stat().st_mode & 0o777)
        self.assertEqual(0o700, self.path.parent.stat().st_mode & 0o777)
        self.assertEqual([self.path], list(self.path.parent.iterdir()))

    def test_shared_file_or_directory_and_symlink_are_rejected(self):
        M.save_state(self.path, {'version': 1, 'active': {}})
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            M.load_state(self.path)
        self.path.chmod(0o600)
        link = self.path.parent / 'link.json'
        link.symlink_to(self.path)
        with self.assertRaises(OSError):
            M.load_state(link)
        self.path.parent.chmod(0o755)
        with self.assertRaises(ValueError):
            M.save_state(self.path, {'version': 1, 'active': {}})

    def test_corrupt_state_does_not_reset_incident_history(self):
        self.path.parent.mkdir(mode=0o700)
        self.path.write_text('{broken')
        self.path.chmod(0o600)
        with self.assertRaises(json.JSONDecodeError):
            M.load_state(self.path)
        self.path.write_text('{"version": 2, "active": {}}')
        with self.assertRaises(ValueError):
            M.load_state(self.path)

    def test_failed_serialization_preserves_previous_state(self):
        original = {'version': 1, 'active': {}}
        M.save_state(self.path, original)
        with self.assertRaises(ValueError):
            M.save_state(self.path, {'invalid': float('nan')})
        self.assertEqual(original, M.load_state(self.path))
        self.assertEqual([self.path], list(self.path.parent.iterdir()))


if __name__ == '__main__':
    unittest.main()
