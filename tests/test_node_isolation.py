"""Exercise the actual kernel boundary, not a mocked sandbox API."""
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'run'))
from isolate_node import enforce


class NodeIsolationTests(unittest.TestCase):
    def test_kernel_denies_operator_files_unix_sockets_and_unselected_ports(self):
        if sys.platform != 'linux' or os.uname().machine != 'x86_64':
            self.skipTest('Linux x86_64 required')
        import ctypes
        if ctypes.CDLL(None).syscall(444, 0, 0, 1) < 6:
            self.skipTest('Landlock ABI 6 required')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            state = root / 'state'; state.mkdir()
            projection = root / 'projection'; projection.mkdir()
            (projection / 'sample').write_text('sample')
            secret = root / 'operator-secret'; secret.write_text('private')
            with socket.socket() as listener:
                listener.bind(('127.0.0.1', 0)); listener.listen()
                port = listener.getsockname()[1]
                read_fd, write_fd = os.pipe()
                child = os.fork()
                if child == 0:
                    os.close(read_fd)
                    results = {}
                    try:
                        enforce([str(projection)], '/nonexistent', str(state), port)
                        def connect(port):
                            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
                                client.settimeout(1); client.connect(('127.0.0.1', port))
                        def probe(name, operation):
                            try:
                                operation(); results[name] = True
                            except OSError:
                                results[name] = False
                        probe('projection_read', lambda: (projection / 'sample').read_text())
                        probe('projection_write', lambda: (projection / 'sample').write_text('changed'))
                        probe('operator_read', secret.read_text)
                        probe('replay_write', lambda: (state / 'replay').write_text('state'))
                        probe('unix_socket', lambda: socket.socket(socket.AF_UNIX))
                        probe('udp_socket', lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
                        probe('selected_tcp', lambda: connect(port))
                        probe('other_tcp', lambda: connect(port + 1))
                        os.write(write_fd, json.dumps(results).encode())
                        os._exit(0)
                    except Exception:
                        os._exit(2)
                os.close(write_fd)
                result = os.read(read_fd, 8192); os.close(read_fd)
                _, status = os.waitpid(child, 0)
                self.assertEqual(status, 0)
                self.assertEqual(json.loads(result), {
                    'projection_read': True, 'projection_write': False, 'operator_read': False,
                    'replay_write': True, 'unix_socket': False, 'udp_socket': False,
                    'selected_tcp': True, 'other_tcp': False})


if __name__ == '__main__':
    unittest.main()
