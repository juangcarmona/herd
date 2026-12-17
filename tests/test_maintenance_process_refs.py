"""Reference visibility and bounded-output tests without host capabilities."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    'maintenance_process_refs', Path(__file__).resolve().parents[1]
    / 'src/collector/maintenance_process_refs.py')
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.proc = Path(self.temporary.name)
        self.request = {'anchors': ['/tmp/private-fixture'], 'ignorePids': []}

    def process(self, pid=234, state='S', flags=0):
        process = self.proc / str(pid)
        process.mkdir()
        (process / 'stat').write_text(f'{pid} (name with ) spaces) {state} 1 1 1 0 0 {flags} 0')
        for key in ('cwd', 'root', 'exe'):
            (process / key).symlink_to('/unrelated')
        for key in ('cmdline', 'environ', 'maps'):
            (process / key).write_bytes(b'')
        (process / 'fd').mkdir()
        return process

    def test_idle_processes_are_completely_inspected(self):
        self.process()
        self.assertEqual({'inUse': False, 'complete': True, 'unreadableCount': 0},
                         M.inspect(self.request, self.proc))

    def test_every_reference_source_detects_use_without_echoing_content(self):
        for source in ('cwd', 'root', 'exe', 'cmdline', 'environ', 'maps', 'fd'):
            with self.subTest(source=source):
                process = self.process(pid=1000 + len(list(self.proc.iterdir())))
                path = process / source
                payload = '/tmp/private-fixture/packages/secret-value'
                if source in ('cwd', 'root', 'exe'):
                    path.unlink()
                    path.symlink_to(payload)
                elif source == 'fd':
                    (path / '5').symlink_to(payload)
                else:
                    path.write_text(payload)
                result = M.inspect(self.request, self.proc)
                self.assertTrue(result['inUse'])
                self.assertEqual({'inUse', 'complete', 'unreadableCount'}, set(result))
                self.assertNotIn('secret', str(result))
                # Each source must establish use on its own.
                import shutil
                shutil.rmtree(process)

    def test_unreadable_live_process_blocks_a_claim_of_no_use(self):
        self.process()
        original = M.os.readlink
        def guarded(path):
            if Path(path).name == 'cwd':
                raise PermissionError('synthetic unreadable reference')
            return original(path)
        with patch.object(M.os, 'readlink', side_effect=guarded):
            self.assertEqual({'inUse': False, 'complete': False, 'unreadableCount': 1},
                             M.inspect(self.request, self.proc))

    def test_missing_live_document_is_incomplete_but_exited_process_is_safe(self):
        process = self.process()
        (process / 'maps').unlink()
        self.assertFalse(M.inspect(self.request, self.proc)['complete'])
        (process / 'stat').write_text('234 (exited) Z 1 1 1 0 0 0')
        self.assertTrue(M.inspect(self.request, self.proc)['complete'])

    def test_explicit_ignored_pid_and_observer_pid(self):
        process = self.process()
        (process / 'environ').write_text('/tmp/private-fixture')
        self.assertFalse(M.inspect(self.request | {'ignorePids': [234]}, self.proc)['inUse'])
        self.assertTrue(M.inspect(self.request, self.proc)['inUse'])

    def test_empty_kernel_thread_without_executable_is_accepted(self):
        process = self.process(flags=0x00200000)
        (process / 'exe').unlink()
        self.assertTrue(M.inspect(self.request, self.proc)['complete'])

    def test_kernel_thread_environment_esrch_is_distinct_from_userspace_gap(self):
        process = self.process(flags=0x00200000)
        original = M.bounded_read
        def guarded(path, deadline):
            if Path(path).name == 'environ':
                raise ProcessLookupError('kernel threads have no userspace environment')
            return original(path, deadline)
        with patch.object(M, 'bounded_read', side_effect=guarded):
            self.assertTrue(M.inspect(self.request, self.proc)['complete'])
            (process / 'stat').write_text('234 (userspace) S 1 1 1 0 0 0')
            self.assertFalse(M.inspect(self.request, self.proc)['complete'])

    def test_process_document_and_process_count_limits_fail_closed(self):
        process = self.process()
        (process / 'maps').write_bytes(b'x' * 33)
        with patch.object(M, 'MAX_DOCUMENT_BYTES', 32):
            self.assertFalse(M.inspect(self.request, self.proc)['complete'])
        with patch.object(M, 'MAX_PROCESSES', 0):
            self.assertFalse(M.inspect(self.request, self.proc)['complete'])

    def test_descriptor_budget_and_deadline_fail_closed(self):
        process = self.process()
        (process / 'fd/2').symlink_to('/unrelated')
        with patch.object(M, 'MAX_DESCRIPTORS', 0):
            self.assertFalse(M.inspect(self.request, self.proc)['complete'])
        with patch.object(M, 'MAX_SECONDS', -1):
            self.assertFalse(M.inspect(self.request, self.proc)['complete'])

    def test_invalid_requests_cannot_expand_scope_or_ignored_population(self):
        invalid = [
            {'anchors': ['/'], 'ignorePids': []},
            {'anchors': ['/tmp'], 'ignorePids': []},
            {'anchors': ['/tmp/fixture/../other'], 'ignorePids': []},
            {'anchors': ['/tmp/fixture/'], 'ignorePids': []},
            {'anchors': [], 'ignorePids': []},
            {'anchors': ['/tmp/fixture'], 'ignorePids': [True]},
            {'anchors': ['/tmp/fixture'], 'ignorePids': list(range(1, 18))},
            self.request | {'extra': 'untrusted'},
        ]
        for request in invalid:
            with self.subTest(request=request), self.assertRaises(ValueError):
                M.inspect(request, self.proc)


if __name__ == '__main__':
    unittest.main()
