"""Validate document listener settings through offline timer rendering."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from local_tls_fixture import create_local_pki
from test_process_integration import DOTNET, ROOT


class DocumentListenerConfiguration(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="herd-doc-config-", dir="/tmp")))
        create_local_pki(self.directory, [])
        policy = self.directory / "policy.json"
        policy.write_text('{"grants": []}')
        policy.chmod(0o600)
        self.runtime = json.loads((ROOT / "config/runtime.example.json").read_text())
        self.runtime.update(socketPath=str(self.directory / "gateway.sock"), stateDirectory=str(self.directory / "state"),
                            agentsDirectory=str(ROOT / "agents"), skillCatalogFile=str(ROOT / ".state/runtime-skills.json"))
        self.listener = {
            "port": 17651, "certificateFile": str(self.directory / "server.pem"),
            "privateKeyFile": str(self.directory / "server.key"), "trustCertificateFile": str(self.directory / "ca.pem"),
            "policyFile": str(policy),
        }

    def render(self, address, allow_private=None, **options):
        listener = {**self.listener, "listenAddress": address, **options}
        if allow_private is not None:
            listener["allowPrivateNetwork"] = allow_private
        config = self.directory / "runtime.json"
        config.write_text(json.dumps({**self.runtime, "documentAnswers": listener}))
        env = {key: value for key, value in os.environ.items() if not key.startswith("HERD_")}
        env["HERD_RUNTIME_CONFIG"] = str(config)
        return subprocess.run([DOTNET, str(ROOT / "src/Herd.ControlPlane/bin/Debug/net10.0/Herd.ControlPlane.dll"),
                               "--render-timers", str(self.directory / "timers")],
                              env=env, capture_output=True, text=True, timeout=10)

    def test_loopback_defaults_and_opted_in_private_addresses_render_offline(self):
        for address, opt_in in (("127.0.0.1", None), ("::1", False), ("192.168.0.3", True),
                                ("10.1.2.3", True), ("172.31.5.6", True)):
            with self.subTest(address=address, opt_in=opt_in):
                result = self.render(address, opt_in)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn("Rendered timer drop-ins", result.stdout)
        self.assertTrue((self.directory / "timers/herd@shepherd.timer.d/schedule.conf").is_file())
        self.assertFalse((self.directory / "gateway.sock").exists())
        self.assertFalse((self.directory / "state").exists())

    def test_private_address_requires_an_explicit_opt_in(self):
        for opt_in in (None, False):
            with self.subTest(opt_in=opt_in):
                result = self.render("192.168.0.3", opt_in)
                self.assertNotEqual(0, result.returncode)
                self.assertIn("Invalid document answer", result.stderr)

    def test_opt_in_rejects_wildcard_public_or_ambiguous_addresses(self):
        for address in ("0.0.0.0", "::", "8.8.8.8", "172.32.0.1", "192.169.0.1", "100.64.0.1",
                        "fd00::1", "::ffff:192.168.0.3", "bastion.home.lan", "192.168.3", "192.168.0.003",
                        "0xc0a80003", "3232235523", "192.168.0.3:17651", " 192.168.0.3"):
            with self.subTest(address=address):
                result = self.render(address, True)
                self.assertNotEqual(0, result.returncode)
                self.assertIn("Invalid document answer listener", result.stderr)

    def test_opt_in_does_not_skip_certificate_or_port_validation(self):
        bad_certificate = self.render("192.168.0.3", True, certificateFile=self.listener["trustCertificateFile"],
                                      privateKeyFile=str(self.directory / "ca.key"))
        self.assertNotEqual(0, bad_certificate.returncode)
        self.assertIn("Document answer server certificate is not trusted", bad_certificate.stderr)
        reserved_port = self.render("192.168.0.3", True, port=17640)
        self.assertNotEqual(0, reserved_port.returncode)
        self.assertIn("Invalid document answer listener", reserved_port.stderr)
