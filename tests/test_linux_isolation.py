import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Isolation(unittest.TestCase):
    def test_real_filesystem_and_network_denials(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            own = base / 'own'; own.mkdir()
            peer = base / 'peer'; peer.mkdir()
            (peer / 'secret').write_text('synthetic-peer-secret')
            app = base / 'app'; app.mkdir()
            policy = app / 'policy'; policy.write_text('operator-policy')
            program = app / 'probe.py'
            program.write_text('''import socket, pathlib, json, os
results={}
for name,op in {
 'peer_read':lambda:pathlib.Path("PEER/secret").read_text(),
 'policy_write':lambda:pathlib.Path("POLICY").write_text("escalate"),
 'direct_inference':lambda:socket.socket(socket.AF_INET,socket.SOCK_STREAM),
 'ipv6':lambda:socket.socket(socket.AF_INET6,socket.SOCK_STREAM),
 'packet':lambda:socket.socket(socket.AF_PACKET,socket.SOCK_RAW),
 'docker_socket':lambda:socket.socket(socket.AF_UNIX).connect('/var/run/docker.sock'),
}.items():
 try: op();results[name]='ALLOWED'
 except (PermissionError,FileNotFoundError): results[name]='DENIED'
pathlib.Path('owned').write_text('allowed')
results['own_state']=pathlib.Path('owned').read_text()
print(json.dumps(results))
'''.replace('PEER', str(peer)).replace('POLICY', str(policy)))
            r = subprocess.run(['/usr/bin/python3', str(ROOT/'run/isolate_agent.py'), '--state', str(own), '--read', str(app), '--', '/usr/bin/python3', str(program)], capture_output=True, text=True, timeout=15)
            self.assertEqual(0, r.returncode, r.stderr)
            data = json.loads(r.stdout)
            self.assertEqual('allowed', data.pop('own_state'))
            self.assertTrue(all(v == 'DENIED' for v in data.values()), data)
            self.assertEqual('operator-policy', policy.read_text())


if __name__ == '__main__':
    unittest.main()
